/**
 * KrishiDrishti – Google Earth Engine export script
 * Paste into https://code.earthengine.google.com and press Run, then start the tasks in the "Tasks" tab.
 *
 * Exports (to your Google Drive folder DRIVE_FOLDER):
 *   kd_periods_<SEASON>.csv        8-day period table (start dates)               – always
 *   kd_fields_<SEASON>.csv         per-field time series at your label points     – RUN_FIELDS
 *   kd_area_<SEASON>*.tif          multi-band image stack over the command area   – RUN_AREA
 *   kd_area_bands_<SEASON>.csv     band names of that stack                        – RUN_AREA
 *   kd_weather_<SEASON>.tif        8-day rain, Tmax, Tmin, ET, PET (500 m)        – RUN_AREA
 *   kd_weather_bands_<SEASON>.csv  band names of the weather stack                – RUN_AREA
 *
 * Per 8-day period t (bands end with _t00, _t01, ...):
 *   Sentinel-2 L2A : ndvi, evi, ndwi (NIR–SWIR), ndre (red-edge), swir1
 *   Sentinel-1 GRD : vv, vh (dB, Lee speckle filter), vhvv (VH–VV in dB)
 *   Weather        : rain (CHIRPS mm), tmax/tmin (ERA5-Land °C), et/pet (MODIS MOD16A2 mm per 8 days)
 * Static          : glcm_contrast, glcm_ent, glcm_idm, glcm_savg (texture of season NIR)
 *
 * Run it once for the TRAINING season (with your crop labels) and once for the CURRENT season
 * (RUN_AREA = true) using the SAME season length so the 8-day periods line up.
 */

// ============================ EDIT THESE ============================
var SEASON = 'rabi_2021_22';            // short name used in file names
var START = '2021-10-16';               // season start (snapped to the MODIS 8-day grid)
var END = '2022-04-30';                 // season end
var LABELS_ASSET = 'projects/YOUR-PROJECT/assets/kd_labels';   // upload datasets/processed/labels_for_gee.csv
var AREA_ASSET = 'projects/YOUR-PROJECT/assets/kd_command_area'; // command-area polygon (or draw "geometry" below)
var USE_DRAWN_GEOMETRY = false;         // true = use the polygon you drew on the map (named "geometry")
var RUN_FIELDS = true;                  // export field time series at LABELS points
var RUN_AREA = false;                   // export the image stack for mapping
var SCALE = 20;                         // metres per pixel for the area stack (10 = finer, 4x bigger files)
var CRS = 'EPSG:32643';                 // UTM 43N (west of 78°E). Use 'EPSG:32644' east of 78°E.
var ORBIT = 'BOTH';                     // Sentinel-1 pass: 'ASCENDING', 'DESCENDING' or 'BOTH'
var DRIVE_FOLDER = 'krishidrishti';
// ====================================================================

var S2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED');
var S2C = ee.ImageCollection('COPERNICUS/S2_CLOUD_PROBABILITY');
var S1 = ee.ImageCollection('COPERNICUS/S1_GRD');
var MOD16 = ee.ImageCollection('MODIS/061/MOD16A2');
var CHIRPS = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY');
var ERA5 = ee.ImageCollection('ECMWF/ERA5_LAND/DAILY_AGGR');

var OPT_BANDS = ['ndvi', 'evi', 'ndwi', 'ndre', 'swir1'];
var SAR_BANDS = ['vv', 'vh', 'vhvv'];
var WX_BANDS = ['rain', 'tmax', 'tmin', 'et', 'pet'];
// int16 scale factors for the area stack (must match backend/config.py SCALE_FACTORS)
var SCALE_FACTORS = {ndvi: 10000, evi: 10000, ndwi: 10000, ndre: 10000, swir1: 10000,
                     vv: 100, vh: 100, vhvv: 100,
                     glcm_contrast: 1, glcm_ent: 1000, glcm_idm: 10000, glcm_savg: 100};

// ----------------------------------------------------------- region
var labels = ee.FeatureCollection(LABELS_ASSET);
var area;
if (RUN_AREA) {
  area = USE_DRAWN_GEOMETRY ? geometry : ee.FeatureCollection(AREA_ASSET).geometry();
}
var region;
if (RUN_AREA && RUN_FIELDS) region = area.bounds().union(labels.geometry().bounds(), 100);
else if (RUN_AREA) region = area;
else region = labels.geometry().bounds();

// ----------------------------------------------------------- 8-day periods on the MODIS grid
function snapToModis(d) {
  d = ee.Date(d);
  var year = d.get('year');
  var doy = d.getRelative('day', 'year');          // 0-based
  var k = ee.Number(doy).divide(8).round();
  return ee.Date.fromYMD(year, 1, 1).advance(k.multiply(8), 'day');
}
var start = snapToModis(START);
var nPeriods = ee.Date(END).difference(start, 'day').divide(8).floor().getInfo();
function tag(t) { return t < 10 ? '_t0' + t : '_t' + t; }

// ----------------------------------------------------------- Sentinel-2
function s2Prepared(s, e, geom) {
  var col = S2.filterBounds(geom).filterDate(s, e).filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 85));
  var clouds = S2C.filterBounds(geom).filterDate(s, e);
  var joined = ee.Join.saveFirst('cloud').apply({
    primary: col, secondary: clouds,
    condition: ee.Filter.equals({leftField: 'system:index', rightField: 'system:index'})
  });
  return ee.ImageCollection(joined).map(function (img) {
    img = ee.Image(img);
    var prob = ee.Image(img.get('cloud')).select('probability');
    var scl = img.select('SCL');
    var clear = prob.lt(40).and(scl.eq(4).or(scl.eq(5)).or(scl.eq(6)).or(scl.eq(7)));
    var r = img.select(['B2', 'B4', 'B5', 'B8', 'B8A', 'B11']).divide(10000);
    var ndvi = r.normalizedDifference(['B8', 'B4']).rename('ndvi');
    var evi = r.expression('2.5 * (N - R) / (N + 6 * R - 7.5 * B + 1)',
      {N: r.select('B8'), R: r.select('B4'), B: r.select('B2')}).clamp(-1, 1).rename('evi');
    var ndwi = r.normalizedDifference(['B8', 'B11']).rename('ndwi');
    var ndre = r.normalizedDifference(['B8A', 'B5']).rename('ndre');
    var swir1 = r.select('B11').rename('swir1');
    return ee.Image.cat([ndvi, evi, ndwi, ndre, swir1]).updateMask(clear)
      .copyProperties(img, ['system:time_start']);
  });
}

// ----------------------------------------------------------- Sentinel-1
function lee(band) { // Lee speckle filter (7x7 window, ENL ~4.4 for IW GRD), input in linear power
  var k = ee.Kernel.square(3);
  var mean = band.reduceNeighborhood(ee.Reducer.mean(), k);
  var variance = band.reduceNeighborhood(ee.Reducer.variance(), k);
  var ci2 = variance.divide(mean.multiply(mean));
  var w = ee.Image(1).subtract(ee.Image(1 / 4.4).divide(ci2)).clamp(0, 1);
  return mean.add(w.multiply(band.subtract(mean)));
}
function s1Prepared(s, e, geom) {
  var col = S1.filterBounds(geom).filterDate(s, e)
    .filter(ee.Filter.eq('instrumentMode', 'IW'))
    .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
    .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'));
  if (ORBIT !== 'BOTH') col = col.filter(ee.Filter.eq('orbitProperties_pass', ORBIT));
  return col.map(function (img) {
    var valid = img.select('VV').gt(-30);
    var lin = ee.Image(10).pow(img.select(['VV', 'VH']).divide(10));
    var vv = lee(lin.select('VV')).rename('vv');
    var vh = lee(lin.select('VH')).rename('vh');
    return vv.addBands(vh).updateMask(valid).copyProperties(img, ['system:time_start']);
  });
}

// ----------------------------------------------------------- empty fallbacks (keep band layout when a period has no image)
var EMPTY_OPT = ee.Image.constant([0, 0, 0, 0, 0]).rename(OPT_BANDS).updateMask(0).toFloat();
var EMPTY_SAR = ee.Image.constant([1, 1]).rename(['vv', 'vh']).updateMask(0).toFloat();
var EMPTY_1 = ee.Image.constant(0).updateMask(0).toFloat();

var s2All = s2Prepared(start, ee.Date(END), region);
var s1All = s1Prepared(start, ee.Date(END), region);

var featureImages = [];
var weatherImages = [];
var periods = [];
for (var t = 0; t < nPeriods; t++) {
  var ps = start.advance(8 * t, 'day');
  var pe = ps.advance(8, 'day');
  var sx = tag(t);

  var opt = s2All.filterDate(ps, pe).merge(ee.ImageCollection([EMPTY_OPT])).median();
  var sarLin = s1All.filterDate(ps, pe).merge(ee.ImageCollection([EMPTY_SAR])).mean();
  var vvDb = sarLin.select('vv').log10().multiply(10);
  var vhDb = sarLin.select('vh').log10().multiply(10);
  var sar = ee.Image.cat([vvDb.rename('vv'), vhDb.rename('vh'), vhDb.subtract(vvDb).rename('vhvv')]);
  featureImages.push(opt.select(OPT_BANDS).addBands(sar)
    .rename(OPT_BANDS.concat(SAR_BANDS).map(function (b) { return b + sx; })));

  var rain = CHIRPS.filterDate(ps, pe).select('precipitation').merge(ee.ImageCollection([EMPTY_1.rename('precipitation')])).sum();
  var temp = ERA5.filterDate(ps, pe).select(['temperature_2m_max', 'temperature_2m_min']).mean().subtract(273.15);
  var et = MOD16.filterDate(ps, pe).select(['ET', 'PET'])
    .merge(ee.ImageCollection([ee.Image.constant([0, 0]).rename(['ET', 'PET']).updateMask(0).toFloat()]))
    .mean().multiply(0.1);
  weatherImages.push(ee.Image.cat([rain, temp, et])
    .rename(WX_BANDS.map(function (b) { return b + sx; })).toFloat());

  periods.push(ee.Feature(null, {t: t, start: ps.format('YYYY-MM-dd'), end: pe.advance(-1, 'day').format('YYYY-MM-dd')}));
}

// texture from the season's median near-infrared band
var nir = S2.filterBounds(region).filterDate(start, ee.Date(END))
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 30)).select('B8').median().divide(100).toInt32();
var glcm = nir.glcmTexture({size: 2})
  .select(['B8_contrast', 'B8_ent', 'B8_idm', 'B8_savg'])
  .rename(['glcm_contrast', 'glcm_ent', 'glcm_idm', 'glcm_savg']).toFloat();

var features = ee.Image.cat(featureImages).addBands(glcm);
var weather = ee.Image.cat(weatherImages);

Export.table.toDrive({
  collection: ee.FeatureCollection(periods), description: 'kd_periods_' + SEASON,
  folder: DRIVE_FOLDER, fileFormat: 'CSV', selectors: ['t', 'start', 'end']
});

// ----------------------------------------------------------- field time series
if (RUN_FIELDS) {
  var table = features.addBands(weather).reduceRegions({
    collection: labels, reducer: ee.Reducer.mean(), scale: 10, tileScale: 8
  });
  Export.table.toDrive({
    collection: table, description: 'kd_fields_' + SEASON, folder: DRIVE_FOLDER, fileFormat: 'CSV'
  });
}

// ----------------------------------------------------------- area stack for maps
if (RUN_AREA) {
  var names = features.bandNames().getInfo();
  var scaled = ee.Image.cat(names.map(function (b) {
    var base = b.replace(/_t\d\d$/, '');
    return features.select(b).multiply(SCALE_FACTORS[base]).round().clamp(-32767, 32767).toInt16();
  })).unmask(-32768).clip(area);
  Export.image.toDrive({
    image: scaled, description: 'kd_area_' + SEASON, folder: DRIVE_FOLDER,
    region: area, scale: SCALE, crs: CRS, maxPixels: 1e11, fileFormat: 'GeoTIFF'
  });
  Export.table.toDrive({
    collection: ee.FeatureCollection([ee.Feature(null, {bands: scaled.bandNames().join(',')})]),
    description: 'kd_area_bands_' + SEASON, folder: DRIVE_FOLDER, fileFormat: 'CSV', selectors: ['bands']
  });
  Export.image.toDrive({
    image: weather.unmask(-9999).clip(area.buffer(5000)), description: 'kd_weather_' + SEASON,
    folder: DRIVE_FOLDER, region: area.buffer(5000).bounds(), scale: 500, crs: CRS, maxPixels: 1e10, fileFormat: 'GeoTIFF'
  });
  Export.table.toDrive({
    collection: ee.FeatureCollection([ee.Feature(null, {bands: weather.bandNames().join(',')})]),
    description: 'kd_weather_bands_' + SEASON, folder: DRIVE_FOLDER, fileFormat: 'CSV', selectors: ['bands']
  });
  Map.centerObject(area, 11);
  Map.addLayer(features.select('ndvi' + tag(Math.floor(nPeriods / 2))), {min: 0, max: 0.9, palette: ['#a6611a', '#f5f5f5', '#1a9641']}, 'NDVI mid-season');
}

print('Season periods:', nPeriods, 'starting', start.format('YYYY-MM-dd'));
print('Feature bands:', features.bandNames().size());
