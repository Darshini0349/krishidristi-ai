// Texts for choosing the state and district, and for the district crop statistics in the report.
// Merged into STRINGS when the app starts (imported by DistrictPick.jsx).
import { STRINGS } from "./strings.js";

const MORE = {
  en: {
    ui: {
      where_field: "Where is your field?", choose_state: "State", choose_district: "District",
      pick_state: "Choose your state", pick_district: "Choose your district", show_district: "Show my district on the map",
      use_gps: "Use my location (GPS)", finding_district: "Finding your district on the map…",
      no_district_data: "The district list is not ready yet. Use your location or the map.",
      district_not_found: "Could not find this district on the map. Use your location instead.",
      district_common: "Most grown in {district}", district_source: "Government crop statistics {years}",
      share_of_farms: "{share}% of farmland in {district}",
    },
    reasons: { common_here: "Widely grown in {district}" },
  },
  hi: {
    ui: {
      where_field: "आपका खेत कहाँ है?", choose_state: "राज्य", choose_district: "ज़िला",
      pick_state: "अपना राज्य चुनें", pick_district: "अपना ज़िला चुनें", show_district: "नक्शे पर मेरा ज़िला दिखाएँ",
      use_gps: "मेरी जगह इस्तेमाल करें (GPS)", finding_district: "नक्शे पर आपका ज़िला ढूँढ रहे हैं…",
      no_district_data: "ज़िलों की सूची अभी तैयार नहीं है। अपनी जगह या नक्शा इस्तेमाल करें।",
      district_not_found: "यह ज़िला नक्शे पर नहीं मिला। अपनी जगह इस्तेमाल करें।",
      district_common: "{district} में सबसे ज़्यादा उगाई जाती हैं", district_source: "सरकारी फसल आँकड़े {years}",
      share_of_farms: "{district} की {share}% खेती की ज़मीन पर",
    },
    reasons: { common_here: "{district} में खूब उगाई जाती है" },
  },
  kn: {
    ui: {
      where_field: "ನಿಮ್ಮ ಹೊಲ ಎಲ್ಲಿದೆ?", choose_state: "ರಾಜ್ಯ", choose_district: "ಜಿಲ್ಲೆ",
      pick_state: "ನಿಮ್ಮ ರಾಜ್ಯ ಆಯ್ಕೆಮಾಡಿ", pick_district: "ನಿಮ್ಮ ಜಿಲ್ಲೆ ಆಯ್ಕೆಮಾಡಿ", show_district: "ನಕ್ಷೆಯಲ್ಲಿ ನನ್ನ ಜಿಲ್ಲೆ ತೋರಿಸಿ",
      use_gps: "ನನ್ನ ಸ್ಥಳ ಬಳಸಿ (GPS)", finding_district: "ನಕ್ಷೆಯಲ್ಲಿ ನಿಮ್ಮ ಜಿಲ್ಲೆ ಹುಡುಕುತ್ತಿದ್ದೇವೆ…",
      no_district_data: "ಜಿಲ್ಲೆಗಳ ಪಟ್ಟಿ ಇನ್ನೂ ಸಿದ್ಧವಾಗಿಲ್ಲ. ನಿಮ್ಮ ಸ್ಥಳ ಅಥವಾ ನಕ್ಷೆ ಬಳಸಿ.",
      district_not_found: "ಈ ಜಿಲ್ಲೆ ನಕ್ಷೆಯಲ್ಲಿ ಸಿಗಲಿಲ್ಲ. ನಿಮ್ಮ ಸ್ಥಳ ಬಳಸಿ.",
      district_common: "{district} ಜಿಲ್ಲೆಯಲ್ಲಿ ಹೆಚ್ಚು ಬೆಳೆಯುವ ಬೆಳೆಗಳು", district_source: "ಸರ್ಕಾರಿ ಬೆಳೆ ಅಂಕಿಅಂಶ {years}",
      share_of_farms: "{district} ಜಿಲ್ಲೆಯ {share}% ಕೃಷಿ ಭೂಮಿಯಲ್ಲಿ",
    },
    reasons: { common_here: "{district} ಜಿಲ್ಲೆಯಲ್ಲಿ ಹೆಚ್ಚಾಗಿ ಬೆಳೆಯುತ್ತಾರೆ" },
  },
  te: {
    ui: {
      where_field: "మీ పొలం ఎక్కడ ఉంది?", choose_state: "రాష్ట్రం", choose_district: "జిల్లా",
      pick_state: "మీ రాష్ట్రం ఎంచుకోండి", pick_district: "మీ జిల్లా ఎంచుకోండి", show_district: "మ్యాప్‌లో నా జిల్లా చూపించు",
      use_gps: "నా స్థానం వాడండి (GPS)", finding_district: "మ్యాప్‌లో మీ జిల్లాను వెతుకుతున్నాం…",
      no_district_data: "జిల్లాల జాబితా ఇంకా సిద్ధం కాలేదు. మీ స్థానం లేదా మ్యాప్ వాడండి.",
      district_not_found: "ఈ జిల్లా మ్యాప్‌లో దొరకలేదు. మీ స్థానం వాడండి.",
      district_common: "{district}లో ఎక్కువగా పండించేవి", district_source: "ప్రభుత్వ పంట గణాంకాలు {years}",
      share_of_farms: "{district}లో {share}% సాగు భూమిలో",
    },
    reasons: { common_here: "{district}లో ఎక్కువగా పండిస్తారు" },
  },
  ta: {
    ui: {
      where_field: "உங்கள் வயல் எங்கே உள்ளது?", choose_state: "மாநிலம்", choose_district: "மாவட்டம்",
      pick_state: "உங்கள் மாநிலத்தைத் தேர்ந்தெடுக்கவும்", pick_district: "உங்கள் மாவட்டத்தைத் தேர்ந்தெடுக்கவும்",
      show_district: "வரைபடத்தில் என் மாவட்டத்தைக் காட்டு",
      use_gps: "என் இருப்பிடத்தைப் பயன்படுத்து (GPS)", finding_district: "வரைபடத்தில் உங்கள் மாவட்டத்தைத் தேடுகிறோம்…",
      no_district_data: "மாவட்டப் பட்டியல் இன்னும் தயாராகவில்லை. உங்கள் இருப்பிடம் அல்லது வரைபடத்தைப் பயன்படுத்தவும்.",
      district_not_found: "இந்த மாவட்டம் வரைபடத்தில் கிடைக்கவில்லை. உங்கள் இருப்பிடத்தைப் பயன்படுத்தவும்.",
      district_common: "{district} மாவட்டத்தில் அதிகம் பயிரிடப்படுபவை", district_source: "அரசு பயிர் புள்ளிவிவரம் {years}",
      share_of_farms: "{district} மாவட்டத்தின் {share}% விவசாய நிலத்தில்",
    },
    reasons: { common_here: "{district} மாவட்டத்தில் பரவலாகப் பயிரிடப்படுகிறது" },
  },
  mr: {
    ui: {
      where_field: "तुमचे शेत कुठे आहे?", choose_state: "राज्य", choose_district: "जिल्हा",
      pick_state: "तुमचे राज्य निवडा", pick_district: "तुमचा जिल्हा निवडा", show_district: "नकाशावर माझा जिल्हा दाखवा",
      use_gps: "माझे ठिकाण वापरा (GPS)", finding_district: "नकाशावर तुमचा जिल्हा शोधत आहोत…",
      no_district_data: "जिल्ह्यांची यादी अजून तयार नाही. तुमचे ठिकाण किंवा नकाशा वापरा.",
      district_not_found: "हा जिल्हा नकाशावर सापडला नाही. तुमचे ठिकाण वापरा.",
      district_common: "{district} मध्ये सर्वाधिक घेतली जाणारी पिके", district_source: "सरकारी पीक आकडेवारी {years}",
      share_of_farms: "{district} मधील {share}% शेतजमिनीवर",
    },
    reasons: { common_here: "{district} मध्ये मोठ्या प्रमाणात घेतले जाते" },
  },
};

for (const [code, groups] of Object.entries(MORE)) {
  if (!STRINGS[code]) continue;
  for (const [group, texts] of Object.entries(groups)) {
    STRINGS[code][group] = { ...(STRINGS[code][group] || {}), ...texts };
  }
}
