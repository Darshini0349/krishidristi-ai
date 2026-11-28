// Texts for the Map / Satellite button and the stricter crop cross-check.
// Merged into STRINGS when the app starts (imported by MapPick.jsx).
import { STRINGS } from "./strings.js";

const MORE = {
  en: {
    ui: { map_view: "Map", satellite_view: "Satellite" },
    check: {
      type_unknown: "A crop is growing here at the right time for {crop}, but in this area the satellite cannot tell which crop it is. Only you know for sure.",
      looks_shrub_and_scrub: "From space this place looks mostly like bushes, not a crop field.",
      looks_grass: "From space this place looks mostly like grass, not a crop field.",
      looks_bare: "From space this place looks mostly like bare land, not a crop field.",
    },
  },
  hi: {
    ui: { map_view: "नक्शा", satellite_view: "उपग्रह" },
    check: {
      type_unknown: "यहाँ {crop} के समय पर फसल उग रही है, पर इस इलाके में उपग्रह यह नहीं पहचान सकता कि कौन-सी फसल है। सही फसल आप ही जानते हैं।",
      looks_shrub_and_scrub: "उपग्रह से यह जगह ज़्यादातर झाड़ियों जैसी दिखती है, खेत जैसी नहीं।",
      looks_grass: "उपग्रह से यह जगह ज़्यादातर घास जैसी दिखती है, खेत जैसी नहीं।",
      looks_bare: "उपग्रह से यह जगह ज़्यादातर खाली ज़मीन जैसी दिखती है, खेत जैसी नहीं।",
    },
  },
  kn: {
    ui: { map_view: "ನಕ್ಷೆ", satellite_view: "ಉಪಗ್ರಹ" },
    check: {
      type_unknown: "ಇಲ್ಲಿ {crop} ಬೆಳೆಯುವ ಸಮಯದಲ್ಲಿ ಬೆಳೆ ಬೆಳೆಯುತ್ತಿದೆ, ಆದರೆ ಈ ಪ್ರದೇಶದಲ್ಲಿ ಯಾವ ಬೆಳೆ ಎಂದು ಉಪಗ್ರಹಕ್ಕೆ ಗುರುತಿಸಲು ಆಗುವುದಿಲ್ಲ. ಸರಿಯಾದ ಬೆಳೆ ನಿಮಗೆ ಮಾತ್ರ ಗೊತ್ತು.",
      looks_shrub_and_scrub: "ಉಪಗ್ರಹದಿಂದ ಈ ಜಾಗ ಹೆಚ್ಚಾಗಿ ಪೊದೆಗಳಂತೆ ಕಾಣುತ್ತದೆ, ಹೊಲದಂತೆ ಅಲ್ಲ.",
      looks_grass: "ಉಪಗ್ರಹದಿಂದ ಈ ಜಾಗ ಹೆಚ್ಚಾಗಿ ಹುಲ್ಲಿನಂತೆ ಕಾಣುತ್ತದೆ, ಹೊಲದಂತೆ ಅಲ್ಲ.",
      looks_bare: "ಉಪಗ್ರಹದಿಂದ ಈ ಜಾಗ ಹೆಚ್ಚಾಗಿ ಖಾಲಿ ಜಮೀನಿನಂತೆ ಕಾಣುತ್ತದೆ, ಹೊಲದಂತೆ ಅಲ್ಲ.",
    },
  },
  te: {
    ui: { map_view: "మ్యాప్", satellite_view: "ఉపగ్రహం" },
    check: {
      type_unknown: "ఇక్కడ {crop} పండే సమయంలో పంట పెరుగుతోంది, కానీ ఈ ప్రాంతంలో ఏ పంటో ఉపగ్రహం గుర్తించలేదు. సరైన పంట మీకే తెలుసు.",
      looks_shrub_and_scrub: "ఉపగ్రహం నుండి ఈ చోటు ఎక్కువగా పొదల్లా కనిపిస్తోంది, పొలంలా కాదు.",
      looks_grass: "ఉపగ్రహం నుండి ఈ చోటు ఎక్కువగా గడ్డిలా కనిపిస్తోంది, పొలంలా కాదు.",
      looks_bare: "ఉపగ్రహం నుండి ఈ చోటు ఎక్కువగా ఖాళీ నేలలా కనిపిస్తోంది, పొలంలా కాదు.",
    },
  },
  ta: {
    ui: { map_view: "வரைபடம்", satellite_view: "செயற்கைக்கோள்" },
    check: {
      type_unknown: "இங்கே {crop} வளரும் காலத்தில் பயிர் வளர்கிறது, ஆனால் இந்தப் பகுதியில் எந்தப் பயிர் என்று செயற்கைக்கோளால் கண்டறிய முடியாது. சரியான பயிர் உங்களுக்கே தெரியும்.",
      looks_shrub_and_scrub: "செயற்கைக்கோளில் இந்த இடம் பெரும்பாலும் புதர்கள் போல் தெரிகிறது, வயல் போல் இல்லை.",
      looks_grass: "செயற்கைக்கோளில் இந்த இடம் பெரும்பாலும் புல் போல் தெரிகிறது, வயல் போல் இல்லை.",
      looks_bare: "செயற்கைக்கோளில் இந்த இடம் பெரும்பாலும் வெற்று நிலம் போல் தெரிகிறது, வயல் போல் இல்லை.",
    },
  },
  mr: {
    ui: { map_view: "नकाशा", satellite_view: "उपग्रह" },
    check: {
      type_unknown: "इथे {crop} च्या हंगामात पीक वाढत आहे, पण या भागात कोणते पीक आहे ते उपग्रहाला ओळखता येत नाही. योग्य पीक फक्त तुम्हालाच माहीत आहे.",
      looks_shrub_and_scrub: "उपग्रहावरून ही जागा बहुतेक झुडपांसारखी दिसते, शेतासारखी नाही.",
      looks_grass: "उपग्रहावरून ही जागा बहुतेक गवतासारखी दिसते, शेतासारखी नाही.",
      looks_bare: "उपग्रहावरून ही जागा बहुतेक मोकळ्या जमिनीसारखी दिसते, शेतासारखी नाही.",
    },
  },
};

for (const [code, groups] of Object.entries(MORE)) {
  if (!STRINGS[code]) continue;
  for (const [group, texts] of Object.entries(groups)) {
    STRINGS[code][group] = { ...(STRINGS[code][group] || {}), ...texts };
  }
}
