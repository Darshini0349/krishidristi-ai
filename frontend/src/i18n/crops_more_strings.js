// Plantation and pond crops: names, checks and advice. Merged into STRINGS when the app starts
// (imported by FieldReport.jsx).
import { STRINGS } from "./strings.js";

const MORE = {
  en: {
    crops: { coconut: "Coconut", arecanut: "Arecanut", banana: "Banana", mango: "Mango", coffee: "Coffee",
      water_chestnut: "Singhara (water chestnut)", fox_nut: "Makhana (fox nut)" },
    ui: {
      not_farm_trees_hint: "If this is your orchard or plantation (coconut, arecanut, mango…), you can still continue.",
      not_farm_water_hint: "If this is your singhara or makhana pond, you can still continue.",
    },
    check: {
      type_unknown_tree: "The satellite sees trees here, but it cannot tell which tree crop it is. Only you know for sure.",
      type_unknown_wetland: "The satellite sees a pond here, but it cannot tell which pond crop it is. Only you know for sure.",
      trees_not_green: "Trees stay green all year, but this place has looked bare for weeks.",
      not_wet: "This crop grows in water, but from space this place looks like dry land.",
      looks_water: "From space this place looks mostly like open water.",
      looks_built: "From space this place looks mostly like buildings.",
    },
    water: { pond: "Grown in water – no irrigation needed" },
    stress: { not_checked: "Not checked for this crop" },
    advice: {
      pond_crop: "This crop grows in standing water. Keep the pond level steady and refill it if it drops a lot in dry weather.",
      tip_trees: "Water the basin around each tree, not the whole field, and cover it with dry leaves or straw to keep the moisture in.",
    },
  },
  hi: {
    crops: { coconut: "नारियल", arecanut: "सुपारी", banana: "केला", mango: "आम", coffee: "कॉफ़ी",
      water_chestnut: "सिंघाड़ा", fox_nut: "मखाना" },
    ui: {
      not_farm_trees_hint: "अगर यह आपका बाग़ या बागान है (नारियल, सुपारी, आम…), तो आप आगे बढ़ सकते हैं।",
      not_farm_water_hint: "अगर यह आपका सिंघाड़ा या मखाना तालाब है, तो आप आगे बढ़ सकते हैं।",
    },
    check: {
      type_unknown_tree: "उपग्रह यहाँ पेड़ देखता है, पर यह नहीं बता सकता कि कौन-सी पेड़ वाली फसल है। सही फसल आप ही जानते हैं।",
      type_unknown_wetland: "उपग्रह यहाँ तालाब देखता है, पर यह नहीं बता सकता कि कौन-सी तालाब वाली फसल है। सही फसल आप ही जानते हैं।",
      trees_not_green: "पेड़ साल भर हरे रहते हैं, पर यह जगह कई हफ़्तों से खाली दिख रही है।",
      not_wet: "यह फसल पानी में उगती है, पर उपग्रह से यह जगह सूखी ज़मीन जैसी दिखती है।",
      looks_water: "उपग्रह से यह जगह ज़्यादातर खुले पानी जैसी दिखती है।",
      looks_built: "उपग्रह से यह जगह ज़्यादातर इमारतों जैसी दिखती है।",
    },
    water: { pond: "पानी में उगती है – सिंचाई की ज़रूरत नहीं" },
    stress: { not_checked: "इस फसल के लिए जाँच नहीं होती" },
    advice: {
      pond_crop: "यह फसल ठहरे पानी में उगती है। तालाब का पानी एक जैसा रखें और सूखे मौसम में बहुत घटे तो फिर भरें।",
      tip_trees: "पूरे खेत में नहीं, हर पेड़ के थाले में पानी दें, और नमी बचाने के लिए उसे सूखी पत्तियों या भूसे से ढकें।",
    },
  },
  kn: {
    crops: { coconut: "ತೆಂಗು", arecanut: "ಅಡಿಕೆ", banana: "ಬಾಳೆ", mango: "ಮಾವು", coffee: "ಕಾಫಿ",
      water_chestnut: "ಸಿಂಘಾರ (ನೀರು ಚೆಸ್ಟ್‌ನಟ್)", fox_nut: "ಮಖಾನ" },
    ui: {
      not_farm_trees_hint: "ಇದು ನಿಮ್ಮ ತೋಟ (ತೆಂಗು, ಅಡಿಕೆ, ಮಾವು…) ಆಗಿದ್ದರೆ, ನೀವು ಮುಂದುವರಿಯಬಹುದು.",
      not_farm_water_hint: "ಇದು ನಿಮ್ಮ ಸಿಂಘಾರ ಅಥವಾ ಮಖಾನ ಕೆರೆ ಆಗಿದ್ದರೆ, ನೀವು ಮುಂದುವರಿಯಬಹುದು.",
    },
    check: {
      type_unknown_tree: "ಉಪಗ್ರಹ ಇಲ್ಲಿ ಮರಗಳನ್ನು ನೋಡುತ್ತದೆ, ಆದರೆ ಯಾವ ತೋಟದ ಬೆಳೆ ಎಂದು ಹೇಳಲು ಆಗುವುದಿಲ್ಲ. ಸರಿಯಾದ ಬೆಳೆ ನಿಮಗೆ ಮಾತ್ರ ಗೊತ್ತು.",
      type_unknown_wetland: "ಉಪಗ್ರಹ ಇಲ್ಲಿ ಕೆರೆಯನ್ನು ನೋಡುತ್ತದೆ, ಆದರೆ ಯಾವ ಕೆರೆ ಬೆಳೆ ಎಂದು ಹೇಳಲು ಆಗುವುದಿಲ್ಲ. ಸರಿಯಾದ ಬೆಳೆ ನಿಮಗೆ ಮಾತ್ರ ಗೊತ್ತು.",
      trees_not_green: "ಮರಗಳು ವರ್ಷಪೂರ್ತಿ ಹಸಿರಾಗಿರುತ್ತವೆ, ಆದರೆ ಈ ಜಾಗ ಹಲವು ವಾರಗಳಿಂದ ಖಾಲಿಯಾಗಿ ಕಾಣುತ್ತಿದೆ.",
      not_wet: "ಈ ಬೆಳೆ ನೀರಿನಲ್ಲಿ ಬೆಳೆಯುತ್ತದೆ, ಆದರೆ ಉಪಗ್ರಹದಿಂದ ಈ ಜಾಗ ಒಣ ಭೂಮಿಯಂತೆ ಕಾಣುತ್ತದೆ.",
      looks_water: "ಉಪಗ್ರಹದಿಂದ ಈ ಜಾಗ ಹೆಚ್ಚಾಗಿ ತೆರೆದ ನೀರಿನಂತೆ ಕಾಣುತ್ತದೆ.",
      looks_built: "ಉಪಗ್ರಹದಿಂದ ಈ ಜಾಗ ಹೆಚ್ಚಾಗಿ ಕಟ್ಟಡಗಳಂತೆ ಕಾಣುತ್ತದೆ.",
    },
    water: { pond: "ನೀರಿನಲ್ಲಿ ಬೆಳೆಯುತ್ತದೆ – ನೀರಾವರಿ ಬೇಕಿಲ್ಲ" },
    stress: { not_checked: "ಈ ಬೆಳೆಗೆ ಪರಿಶೀಲನೆ ಇಲ್ಲ" },
    advice: {
      pond_crop: "ಈ ಬೆಳೆ ನಿಂತ ನೀರಿನಲ್ಲಿ ಬೆಳೆಯುತ್ತದೆ. ಕೆರೆಯ ನೀರಿನ ಮಟ್ಟ ಸ್ಥಿರವಾಗಿಡಿ, ಒಣ ಹವಾಮಾನದಲ್ಲಿ ತುಂಬಾ ಕಡಿಮೆಯಾದರೆ ಮತ್ತೆ ತುಂಬಿಸಿ.",
      tip_trees: "ಇಡೀ ಹೊಲಕ್ಕಲ್ಲ, ಪ್ರತಿ ಮರದ ಪಾತಿಗೆ ನೀರು ಕೊಡಿ, ತೇವಾಂಶ ಉಳಿಸಲು ಒಣ ಎಲೆ ಅಥವಾ ಹುಲ್ಲಿನಿಂದ ಮುಚ್ಚಿ.",
    },
  },
  te: {
    crops: { coconut: "కొబ్బరి", arecanut: "వక్క", banana: "అరటి", mango: "మామిడి", coffee: "కాఫీ",
      water_chestnut: "సింఘాడా (నీటి చెస్ట్‌నట్)", fox_nut: "మఖానా" },
    ui: {
      not_farm_trees_hint: "ఇది మీ తోట (కొబ్బరి, వక్క, మామిడి…) అయితే, మీరు ముందుకు వెళ్ళవచ్చు.",
      not_farm_water_hint: "ఇది మీ సింఘాడా లేదా మఖానా చెరువు అయితే, మీరు ముందుకు వెళ్ళవచ్చు.",
    },
    check: {
      type_unknown_tree: "ఉపగ్రహం ఇక్కడ చెట్లను చూస్తోంది, కానీ ఏ తోట పంటో చెప్పలేదు. సరైన పంట మీకే తెలుసు.",
      type_unknown_wetland: "ఉపగ్రహం ఇక్కడ చెరువును చూస్తోంది, కానీ ఏ చెరువు పంటో చెప్పలేదు. సరైన పంట మీకే తెలుసు.",
      trees_not_green: "చెట్లు ఏడాది పొడవునా పచ్చగా ఉంటాయి, కానీ ఈ చోటు చాలా వారాలుగా ఖాళీగా కనిపిస్తోంది.",
      not_wet: "ఈ పంట నీటిలో పెరుగుతుంది, కానీ ఉపగ్రహం నుండి ఈ చోటు పొడి నేలలా కనిపిస్తోంది.",
      looks_water: "ఉపగ్రహం నుండి ఈ చోటు ఎక్కువగా నీటిలా కనిపిస్తోంది.",
      looks_built: "ఉపగ్రహం నుండి ఈ చోటు ఎక్కువగా భవనాల్లా కనిపిస్తోంది.",
    },
    water: { pond: "నీటిలో పెరుగుతుంది – నీటిపారుదల అవసరం లేదు" },
    stress: { not_checked: "ఈ పంటకు పరిశీలన లేదు" },
    advice: {
      pond_crop: "ఈ పంట నిలిచిన నీటిలో పెరుగుతుంది. చెరువు నీటి మట్టం స్థిరంగా ఉంచండి, ఎండ కాలంలో బాగా తగ్గితే మళ్ళీ నింపండి.",
      tip_trees: "పొలమంతా కాకుండా ప్రతి చెట్టు పాదుకు నీరు పెట్టండి, తేమ నిలవడానికి ఎండు ఆకులు లేదా గడ్డితో కప్పండి.",
    },
  },
  ta: {
    crops: { coconut: "தென்னை", arecanut: "பாக்கு", banana: "வாழை", mango: "மா", coffee: "காபி",
      water_chestnut: "சிங்காரா (நீர் கஷ்கொட்டை)", fox_nut: "மக்கானா" },
    ui: {
      not_farm_trees_hint: "இது உங்கள் தோப்பு (தென்னை, பாக்கு, மா…) என்றால், நீங்கள் தொடரலாம்.",
      not_farm_water_hint: "இது உங்கள் சிங்காரா அல்லது மக்கானா குளம் என்றால், நீங்கள் தொடரலாம்.",
    },
    check: {
      type_unknown_tree: "செயற்கைக்கோள் இங்கே மரங்களைப் பார்க்கிறது, ஆனால் எந்தத் தோப்புப் பயிர் என்று சொல்ல முடியாது. சரியான பயிர் உங்களுக்கே தெரியும்.",
      type_unknown_wetland: "செயற்கைக்கோள் இங்கே குளத்தைப் பார்க்கிறது, ஆனால் எந்தக் குளப் பயிர் என்று சொல்ல முடியாது. சரியான பயிர் உங்களுக்கே தெரியும்.",
      trees_not_green: "மரங்கள் ஆண்டு முழுவதும் பசுமையாக இருக்கும், ஆனால் இந்த இடம் பல வாரங்களாக வெறுமையாகத் தெரிகிறது.",
      not_wet: "இந்தப் பயிர் நீரில் வளரும், ஆனால் செயற்கைக்கோளில் இந்த இடம் வறண்ட நிலம் போல் தெரிகிறது.",
      looks_water: "செயற்கைக்கோளில் இந்த இடம் பெரும்பாலும் திறந்த நீர் போல் தெரிகிறது.",
      looks_built: "செயற்கைக்கோளில் இந்த இடம் பெரும்பாலும் கட்டடங்கள் போல் தெரிகிறது.",
    },
    water: { pond: "நீரில் வளரும் – பாசனம் தேவையில்லை" },
    stress: { not_checked: "இந்தப் பயிருக்குச் சோதனை இல்லை" },
    advice: {
      pond_crop: "இந்தப் பயிர் தேங்கிய நீரில் வளரும். குளத்து நீர் மட்டத்தை நிலையாக வையுங்கள், வறண்ட காலத்தில் மிகவும் குறைந்தால் மீண்டும் நிரப்புங்கள்.",
      tip_trees: "வயல் முழுவதற்கும் அல்ல, ஒவ்வொரு மரத்தின் பாத்திக்கும் தண்ணீர் விடுங்கள், ஈரம் காக்க காய்ந்த இலை அல்லது வைக்கோலால் மூடுங்கள்.",
    },
  },
  mr: {
    crops: { coconut: "नारळ", arecanut: "सुपारी", banana: "केळी", mango: "आंबा", coffee: "कॉफी",
      water_chestnut: "शिंगाडा", fox_nut: "मखाना" },
    ui: {
      not_farm_trees_hint: "ही तुमची बाग (नारळ, सुपारी, आंबा…) असेल तर तुम्ही पुढे जाऊ शकता.",
      not_farm_water_hint: "हे तुमचे शिंगाडा किंवा मखाना तळे असेल तर तुम्ही पुढे जाऊ शकता.",
    },
    check: {
      type_unknown_tree: "उपग्रहाला इथे झाडे दिसतात, पण कोणते बागायती पीक आहे ते सांगता येत नाही. योग्य पीक फक्त तुम्हालाच माहीत आहे.",
      type_unknown_wetland: "उपग्रहाला इथे तळे दिसते, पण कोणते तळ्यातील पीक आहे ते सांगता येत नाही. योग्य पीक फक्त तुम्हालाच माहीत आहे.",
      trees_not_green: "झाडे वर्षभर हिरवी राहतात, पण ही जागा अनेक आठवड्यांपासून मोकळी दिसते.",
      not_wet: "हे पीक पाण्यात वाढते, पण उपग्रहावरून ही जागा कोरड्या जमिनीसारखी दिसते.",
      looks_water: "उपग्रहावरून ही जागा बहुतेक मोकळ्या पाण्यासारखी दिसते.",
      looks_built: "उपग्रहावरून ही जागा बहुतेक इमारतींसारखी दिसते.",
    },
    water: { pond: "पाण्यात वाढते – सिंचनाची गरज नाही" },
    stress: { not_checked: "या पिकासाठी तपासणी नाही" },
    advice: {
      pond_crop: "हे पीक साचलेल्या पाण्यात वाढते. तळ्याची पाणीपातळी स्थिर ठेवा आणि कोरड्या हवामानात खूप कमी झाल्यास पुन्हा भरा.",
      tip_trees: "संपूर्ण शेताला नव्हे, प्रत्येक झाडाच्या आळ्यात पाणी द्या आणि ओलावा टिकवण्यासाठी सुकी पाने किंवा पेंढ्याने झाका.",
    },
  },
};

for (const [code, groups] of Object.entries(MORE)) {
  if (!STRINGS[code]) continue;
  for (const [group, texts] of Object.entries(groups)) {
    STRINGS[code][group] = { ...(STRINGS[code][group] || {}), ...texts };
  }
}
