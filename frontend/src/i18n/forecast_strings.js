// Texts for the rain forecast and the loading steps. Merged into STRINGS when the app starts
// (imported by FieldReport.jsx).
import { STRINGS } from "./strings.js";

const MORE = {
  en: {
    ui: {
      rain_forecast: "Rain in the next 7 days", today: "Today",
      rain_next_days: "About {rain} mm of rain is expected in the next 3 days",
      load_step_0: "Finding your field on the satellite map…",
      load_step_1: "Reading 6 months of satellite photos and radar…",
      load_step_2: "Checking rain and weather…",
      load_step_3: "Preparing your advice… almost done.",
    },
    water: {
      wait_rain: "Rain is coming (about {rain} mm). Wait before watering",
      if_no_rain: "If the rain does not come in 3 days:",
    },
    advice: {
      wait_for_rain: "About {rain} mm of rain is expected in the next 3 days, so you can skip watering for now. Check again after the rain.",
      heavy_rain_ahead: "Heavy rain (about {rain} mm) is expected in the next 3 days. Keep field drains open so water does not stand in the field.",
    },
  },
  hi: {
    ui: {
      rain_forecast: "अगले 7 दिनों में बारिश", today: "आज",
      rain_next_days: "अगले 3 दिनों में लगभग {rain} मिमी बारिश होने की उम्मीद है",
      load_step_0: "उपग्रह नक्शे पर आपका खेत ढूँढ रहे हैं…",
      load_step_1: "6 महीने की उपग्रह तस्वीरें और रडार पढ़ रहे हैं…",
      load_step_2: "बारिश और मौसम देख रहे हैं…",
      load_step_3: "आपकी सलाह तैयार हो रही है… बस थोड़ा और।",
    },
    water: {
      wait_rain: "बारिश आने वाली है (लगभग {rain} मिमी)। पानी देने से पहले रुकें",
      if_no_rain: "अगर 3 दिन में बारिश न हो तो:",
    },
    advice: {
      wait_for_rain: "अगले 3 दिनों में लगभग {rain} मिमी बारिश की उम्मीद है, इसलिए अभी पानी न दें। बारिश के बाद फिर देखें।",
      heavy_rain_ahead: "अगले 3 दिनों में तेज़ बारिश (लगभग {rain} मिमी) की उम्मीद है। खेत की नालियाँ खुली रखें ताकि पानी खेत में न रुके।",
    },
  },
  kn: {
    ui: {
      rain_forecast: "ಮುಂದಿನ 7 ದಿನಗಳ ಮಳೆ", today: "ಇಂದು",
      rain_next_days: "ಮುಂದಿನ 3 ದಿನಗಳಲ್ಲಿ ಸುಮಾರು {rain} ಮಿಮೀ ಮಳೆ ನಿರೀಕ್ಷಿಸಲಾಗಿದೆ",
      load_step_0: "ಉಪಗ್ರಹ ನಕ್ಷೆಯಲ್ಲಿ ನಿಮ್ಮ ಹೊಲವನ್ನು ಹುಡುಕುತ್ತಿದ್ದೇವೆ…",
      load_step_1: "6 ತಿಂಗಳ ಉಪಗ್ರಹ ಚಿತ್ರಗಳು ಮತ್ತು ರಾಡಾರ್ ಓದುತ್ತಿದ್ದೇವೆ…",
      load_step_2: "ಮಳೆ ಮತ್ತು ಹವಾಮಾನ ನೋಡುತ್ತಿದ್ದೇವೆ…",
      load_step_3: "ನಿಮ್ಮ ಸಲಹೆ ಸಿದ್ಧವಾಗುತ್ತಿದೆ… ಇನ್ನೇನು ಮುಗಿಯಿತು.",
    },
    water: {
      wait_rain: "ಮಳೆ ಬರಲಿದೆ (ಸುಮಾರು {rain} ಮಿಮೀ). ನೀರು ಕೊಡುವ ಮೊದಲು ಕಾಯಿರಿ",
      if_no_rain: "3 ದಿನಗಳಲ್ಲಿ ಮಳೆ ಬರದಿದ್ದರೆ:",
    },
    advice: {
      wait_for_rain: "ಮುಂದಿನ 3 ದಿನಗಳಲ್ಲಿ ಸುಮಾರು {rain} ಮಿಮೀ ಮಳೆ ನಿರೀಕ್ಷಿಸಲಾಗಿದೆ, ಆದ್ದರಿಂದ ಈಗ ನೀರು ಕೊಡಬೇಡಿ. ಮಳೆಯ ನಂತರ ಮತ್ತೆ ನೋಡಿ.",
      heavy_rain_ahead: "ಮುಂದಿನ 3 ದಿನಗಳಲ್ಲಿ ಭಾರೀ ಮಳೆ (ಸುಮಾರು {rain} ಮಿಮೀ) ನಿರೀಕ್ಷಿಸಲಾಗಿದೆ. ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಕಾಲುವೆಗಳನ್ನು ತೆರೆದಿಡಿ.",
    },
  },
  te: {
    ui: {
      rain_forecast: "రాబోయే 7 రోజుల వర్షం", today: "ఈరోజు",
      rain_next_days: "రాబోయే 3 రోజుల్లో సుమారు {rain} మి.మీ వర్షం కురిసే అవకాశం ఉంది",
      load_step_0: "ఉపగ్రహ మ్యాప్‌లో మీ పొలాన్ని వెతుకుతున్నాం…",
      load_step_1: "6 నెలల ఉపగ్రహ చిత్రాలు, రాడార్ చదువుతున్నాం…",
      load_step_2: "వర్షం, వాతావరణం చూస్తున్నాం…",
      load_step_3: "మీ సలహా సిద్ధమవుతోంది… దాదాపు అయిపోయింది.",
    },
    water: {
      wait_rain: "వర్షం రాబోతోంది (సుమారు {rain} మి.మీ). నీరు పెట్టే ముందు ఆగండి",
      if_no_rain: "3 రోజుల్లో వర్షం రాకపోతే:",
    },
    advice: {
      wait_for_rain: "రాబోయే 3 రోజుల్లో సుమారు {rain} మి.మీ వర్షం కురిసే అవకాశం ఉంది, కాబట్టి ఇప్పుడు నీరు పెట్టకండి. వర్షం తర్వాత మళ్ళీ చూడండి.",
      heavy_rain_ahead: "రాబోయే 3 రోజుల్లో భారీ వర్షం (సుమారు {rain} మి.మీ) కురిసే అవకాశం ఉంది. పొలంలో నీరు నిలవకుండా కాలువలు తెరిచి ఉంచండి.",
    },
  },
  ta: {
    ui: {
      rain_forecast: "அடுத்த 7 நாட்களில் மழை", today: "இன்று",
      rain_next_days: "அடுத்த 3 நாட்களில் சுமார் {rain} மி.மீ மழை எதிர்பார்க்கப்படுகிறது",
      load_step_0: "செயற்கைக்கோள் வரைபடத்தில் உங்கள் வயலைத் தேடுகிறோம்…",
      load_step_1: "6 மாத செயற்கைக்கோள் படங்களையும் ரேடாரையும் படிக்கிறோம்…",
      load_step_2: "மழை மற்றும் வானிலையைப் பார்க்கிறோம்…",
      load_step_3: "உங்கள் ஆலோசனை தயாராகிறது… கிட்டத்தட்ட முடிந்தது.",
    },
    water: {
      wait_rain: "மழை வருகிறது (சுமார் {rain} மி.மீ). தண்ணீர் பாய்ச்சும் முன் காத்திருங்கள்",
      if_no_rain: "3 நாட்களில் மழை வரவில்லை என்றால்:",
    },
    advice: {
      wait_for_rain: "அடுத்த 3 நாட்களில் சுமார் {rain} மி.மீ மழை எதிர்பார்க்கப்படுகிறது, எனவே இப்போது தண்ணீர் பாய்ச்ச வேண்டாம். மழைக்குப் பிறகு மீண்டும் பாருங்கள்.",
      heavy_rain_ahead: "அடுத்த 3 நாட்களில் கனமழை (சுமார் {rain} மி.மீ) எதிர்பார்க்கப்படுகிறது. வயலில் தண்ணீர் தேங்காமல் இருக்க வடிகால்களைத் திறந்து வையுங்கள்.",
    },
  },
  mr: {
    ui: {
      rain_forecast: "पुढील 7 दिवसांतील पाऊस", today: "आज",
      rain_next_days: "पुढील 3 दिवसांत सुमारे {rain} मिमी पाऊस अपेक्षित आहे",
      load_step_0: "उपग्रह नकाशावर तुमचे शेत शोधत आहोत…",
      load_step_1: "6 महिन्यांची उपग्रह छायाचित्रे आणि रडार वाचत आहोत…",
      load_step_2: "पाऊस आणि हवामान पाहत आहोत…",
      load_step_3: "तुमचा सल्ला तयार होत आहे… जवळजवळ झाले.",
    },
    water: {
      wait_rain: "पाऊस येणार आहे (सुमारे {rain} मिमी). पाणी देण्यापूर्वी थांबा",
      if_no_rain: "3 दिवसांत पाऊस आला नाही तर:",
    },
    advice: {
      wait_for_rain: "पुढील 3 दिवसांत सुमारे {rain} मिमी पाऊस अपेक्षित आहे, म्हणून आता पाणी देऊ नका. पावसानंतर पुन्हा पाहा.",
      heavy_rain_ahead: "पुढील 3 दिवसांत मुसळधार पाऊस (सुमारे {rain} मिमी) अपेक्षित आहे. शेतात पाणी साचू नये म्हणून चर उघडे ठेवा.",
    },
  },
};

for (const [code, groups] of Object.entries(MORE)) {
  if (!STRINGS[code]) continue;
  for (const [group, texts] of Object.entries(groups)) {
    STRINGS[code][group] = { ...(STRINGS[code][group] || {}), ...texts };
  }
}
