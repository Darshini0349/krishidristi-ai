// Texts for field outlines, place names, the farmland check and the crop cross-check (and live mode).
// Merged into STRINGS when the app starts; strings.js itself stays unchanged.
import { STRINGS } from "./strings.js";

const MORE = {
    en: {
        ui: {
            which_crop: "Which crop is in your field?", ask_crop_why: "Tap your crop. We will then give water advice for your field.",
            loading_slow: "Getting fresh satellite data for your field. This can take up to a minute.",
            draw_hint: "Tap each corner of your field", corners: "{n} corners marked", undo: "Undo", clear: "Start again",
            min_corners: "Mark at least 3 corners", acres_label: "{acres} acres",
            not_farm: "This place does not look like farmland.", seen_as: "From space it looks like: {what}",
            mark_again: "Mark my field again", still_my_field: "It is my field – continue", change_crop: "Change crop",
            field_too_big: "This outline is too big. Mark only your own field.",
            field_too_small: "This outline is too small. Tap all the corners of your field.",
            bad_field: "Please mark at least 3 corners of your field.",
        },
        stress: { young: "Plants too young to check" },
        landcover: {
            built: "buildings or roads", water: "water", trees: "trees or forest", snow_and_ice: "snow", crops: "farmland",
            grass: "grass", bare: "bare land", shrub_and_scrub: "bushes", flooded_vegetation: "wet land",
        },
        check: {
            ok: "Matches what the satellite sees", title_mismatch: "Please check the crop", title_unsure: "Not confirmed yet",
            no_crop: "The satellite saw almost no crop here in the last 6 months.",
            season: "The growing time seen from space does not match {crop}.",
            model: "From space this field looks more like {other}.",
            green_now: "The satellite sees a green crop here now.",
            young: "Too early for the satellite to confirm. Check again in 3–4 weeks.",
        },
        water: { field_total: "For your field ({acres} acres): about {litres} litres" },
    },
    hi: {
        ui: {
            which_crop: "आपके खेत में कौन-सी फसल है?", ask_crop_why: "अपनी फसल चुनें। फिर हम आपके खेत के लिए पानी की सलाह देंगे।",
            loading_slow: "आपके खेत का ताज़ा उपग्रह डेटा ला रहे हैं। इसमें एक मिनट तक लग सकता है।",
            draw_hint: "अपने खेत के हर कोने पर टैप करें", corners: "{n} कोने लगाए", undo: "वापस लें", clear: "फिर से शुरू करें",
            min_corners: "कम से कम 3 कोने लगाएँ", acres_label: "{acres} एकड़",
            not_farm: "यह जगह खेत जैसी नहीं दिखती।", seen_as: "उपग्रह से यह दिखता है: {what}",
            mark_again: "खेत फिर से चिह्नित करें", still_my_field: "यह मेरा खेत है – आगे बढ़ें", change_crop: "फसल बदलें",
            field_too_big: "यह घेरा बहुत बड़ा है। केवल अपना खेत चिह्नित करें।",
            field_too_small: "यह घेरा बहुत छोटा है। खेत के सभी कोनों पर टैप करें।",
            bad_field: "कृपया खेत के कम से कम 3 कोने चिह्नित करें।",
        },
        stress: { young: "पौधे अभी जाँच के लिए बहुत छोटे हैं" },
        landcover: {
            built: "मकान या सड़क", water: "पानी", trees: "पेड़ या जंगल", snow_and_ice: "बर्फ", crops: "खेत",
            grass: "घास", bare: "खाली ज़मीन", shrub_and_scrub: "झाड़ियाँ", flooded_vegetation: "गीली ज़मीन",
        },
        check: {
            ok: "उपग्रह से मेल खाता है", title_mismatch: "कृपया फसल जाँचें", title_unsure: "अभी पक्का नहीं",
            no_crop: "पिछले 6 महीनों में उपग्रह को यहाँ लगभग कोई फसल नहीं दिखी।",
            season: "अंतरिक्ष से दिखा उगने का समय {crop} से मेल नहीं खाता।",
            model: "अंतरिक्ष से यह खेत {other} जैसा दिखता है।",
            green_now: "उपग्रह को यहाँ अभी हरी फसल दिख रही है।",
            young: "उपग्रह के लिए अभी पुष्टि करना जल्दी है। 3–4 हफ़्ते बाद फिर देखें।",
        },
        water: { field_total: "आपके खेत ({acres} एकड़) के लिए: लगभग {litres} लीटर" },
    },
    kn: {
        ui: {
            which_crop: "ನಿಮ್ಮ ಹೊಲದಲ್ಲಿ ಯಾವ ಬೆಳೆ ಇದೆ?", ask_crop_why: "ನಿಮ್ಮ ಬೆಳೆಯನ್ನು ಆಯ್ಕೆ ಮಾಡಿ. ನಂತರ ನಿಮ್ಮ ಹೊಲಕ್ಕೆ ನೀರಿನ ಸಲಹೆ ನೀಡುತ್ತೇವೆ.",
            loading_slow: "ನಿಮ್ಮ ಹೊಲದ ಹೊಸ ಉಪಗ್ರಹ ಮಾಹಿತಿ ತರುತ್ತಿದ್ದೇವೆ. ಒಂದು ನಿಮಿಷದವರೆಗೆ ಆಗಬಹುದು.",
            draw_hint: "ನಿಮ್ಮ ಹೊಲದ ಪ್ರತಿ ಮೂಲೆಯನ್ನು ಮುಟ್ಟಿ", corners: "{n} ಮೂಲೆಗಳು ಗುರುತಾಗಿವೆ", undo: "ಹಿಂದಕ್ಕೆ", clear: "ಮತ್ತೆ ಶುರು ಮಾಡಿ",
            min_corners: "ಕನಿಷ್ಠ 3 ಮೂಲೆಗಳನ್ನು ಗುರುತಿಸಿ", acres_label: "{acres} ಎಕರೆ",
            not_farm: "ಈ ಸ್ಥಳ ಹೊಲದಂತೆ ಕಾಣುತ್ತಿಲ್ಲ.", seen_as: "ಉಪಗ್ರಹದಿಂದ ಇದು ಕಾಣುತ್ತಿರುವುದು: {what}",
            mark_again: "ಹೊಲವನ್ನು ಮತ್ತೆ ಗುರುತಿಸಿ", still_my_field: "ಇದು ನನ್ನ ಹೊಲ – ಮುಂದುವರಿಸಿ", change_crop: "ಬೆಳೆ ಬದಲಿಸಿ",
            field_too_big: "ಈ ಗಡಿ ತುಂಬಾ ದೊಡ್ಡದು. ನಿಮ್ಮ ಹೊಲವನ್ನು ಮಾತ್ರ ಗುರುತಿಸಿ.",
            field_too_small: "ಈ ಗಡಿ ತುಂಬಾ ಚಿಕ್ಕದು. ಹೊಲದ ಎಲ್ಲ ಮೂಲೆಗಳನ್ನು ಮುಟ್ಟಿ.",
            bad_field: "ದಯವಿಟ್ಟು ಹೊಲದ ಕನಿಷ್ಠ 3 ಮೂಲೆಗಳನ್ನು ಗುರುತಿಸಿ.",
        },
        stress: { young: "ಸಸಿಗಳು ಪರಿಶೀಲಿಸಲು ಇನ್ನೂ ತುಂಬಾ ಚಿಕ್ಕವು" },
        landcover: {
            built: "ಮನೆ ಅಥವಾ ರಸ್ತೆ", water: "ನೀರು", trees: "ಮರಗಳು ಅಥವಾ ಕಾಡು", snow_and_ice: "ಹಿಮ", crops: "ಹೊಲ",
            grass: "ಹುಲ್ಲು", bare: "ಖಾಲಿ ಭೂಮಿ", shrub_and_scrub: "ಪೊದೆಗಳು", flooded_vegetation: "ತೇವದ ಭೂಮಿ",
        },
        check: {
            ok: "ಉಪಗ್ರಹ ನೋಡಿದ್ದಕ್ಕೆ ಹೊಂದುತ್ತದೆ", title_mismatch: "ದಯವಿಟ್ಟು ಬೆಳೆಯನ್ನು ಪರಿಶೀಲಿಸಿ", title_unsure: "ಇನ್ನೂ ಖಚಿತವಾಗಿಲ್ಲ",
            no_crop: "ಕಳೆದ 6 ತಿಂಗಳಲ್ಲಿ ಉಪಗ್ರಹಕ್ಕೆ ಇಲ್ಲಿ ಬಹುತೇಕ ಯಾವುದೇ ಬೆಳೆ ಕಾಣಲಿಲ್ಲ.",
            season: "ಅಂತರಿಕ್ಷದಿಂದ ಕಂಡ ಬೆಳವಣಿಗೆಯ ಸಮಯ {crop}ಗೆ ಹೊಂದುತ್ತಿಲ್ಲ.",
            model: "ಅಂತರಿಕ್ಷದಿಂದ ಈ ಹೊಲ {other} ಬೆಳೆಯಂತೆ ಕಾಣುತ್ತದೆ.",
            green_now: "ಉಪಗ್ರಹಕ್ಕೆ ಇಲ್ಲಿ ಈಗ ಹಸಿರು ಬೆಳೆ ಕಾಣುತ್ತಿದೆ.",
            young: "ಉಪಗ್ರಹ ದೃಢಪಡಿಸಲು ಇನ್ನೂ ಬೇಗ. 3–4 ವಾರಗಳ ನಂತರ ಮತ್ತೆ ನೋಡಿ.",
        },
        water: { field_total: "ನಿಮ್ಮ ಹೊಲಕ್ಕೆ ({acres} ಎಕರೆ): ಸುಮಾರು {litres} ಲೀಟರ್" },
    },
    te: {
        ui: {
            which_crop: "మీ పొలంలో ఏ పంట ఉంది?", ask_crop_why: "మీ పంటను ఎంచుకోండి. తర్వాత మీ పొలానికి నీటి సలహా ఇస్తాం.",
            loading_slow: "మీ పొలం కోసం తాజా ఉపగ్రహ సమాచారం తెస్తున్నాం. ఒక నిమిషం వరకు పట్టవచ్చు.",
            draw_hint: "మీ పొలం ప్రతి మూలను తాకండి", corners: "{n} మూలలు గుర్తించారు", undo: "వెనక్కి", clear: "మళ్లీ మొదలుపెట్టండి",
            min_corners: "కనీసం 3 మూలలు గుర్తించండి", acres_label: "{acres} ఎకరాలు",
            not_farm: "ఈ ప్రదేశం పొలంలా కనిపించడం లేదు.", seen_as: "ఉపగ్రహం నుండి ఇది ఇలా కనిపిస్తోంది: {what}",
            mark_again: "పొలాన్ని మళ్లీ గుర్తించండి", still_my_field: "ఇది నా పొలమే – కొనసాగించండి", change_crop: "పంట మార్చండి",
            field_too_big: "ఈ హద్దు చాలా పెద్దది. మీ పొలాన్ని మాత్రమే గుర్తించండి.",
            field_too_small: "ఈ హద్దు చాలా చిన్నది. పొలం అన్ని మూలలను తాకండి.",
            bad_field: "దయచేసి పొలం కనీసం 3 మూలలను గుర్తించండి.",
        },
        stress: { young: "మొక్కలు పరిశీలించడానికి ఇంకా చాలా చిన్నవి" },
        landcover: {
            built: "ఇళ్లు లేదా రోడ్లు", water: "నీరు", trees: "చెట్లు లేదా అడవి", snow_and_ice: "మంచు", crops: "పొలం",
            grass: "గడ్డి", bare: "ఖాళీ నేల", shrub_and_scrub: "పొదలు", flooded_vegetation: "తడి నేల",
        },
        check: {
            ok: "ఉపగ్రహం చూసినదానితో సరిపోతుంది", title_mismatch: "దయచేసి పంటను సరిచూడండి", title_unsure: "ఇంకా నిర్ధారణ కాలేదు",
            no_crop: "గత 6 నెలల్లో ఉపగ్రహానికి ఇక్కడ దాదాపు పంట కనిపించలేదు.",
            season: "అంతరిక్షం నుండి కనిపించిన పెరుగుదల సమయం {crop}కు సరిపోవడం లేదు.",
            model: "అంతరిక్షం నుండి ఈ పొలం {other} లా కనిపిస్తోంది.",
            green_now: "ఉపగ్రహానికి ఇక్కడ ఇప్పుడు పచ్చని పంట కనిపిస్తోంది.",
            young: "ఉపగ్రహం నిర్ధారించడానికి ఇంకా తొందర. 3–4 వారాల తర్వాత మళ్లీ చూడండి.",
        },
        water: { field_total: "మీ పొలానికి ({acres} ఎకరాలు): సుమారు {litres} లీటర్లు" },
    },
    ta: {
        ui: {
            which_crop: "உங்கள் வயலில் எந்தப் பயிர் உள்ளது?", ask_crop_why: "உங்கள் பயிரைத் தேர்ந்தெடுக்கவும். பிறகு உங்கள் வயலுக்கு நீர் ஆலோசனை தருவோம்.",
            loading_slow: "உங்கள் வயலுக்கான புதிய செயற்கைக்கோள் தகவலைப் பெறுகிறோம். ஒரு நிமிடம் வரை ஆகலாம்.",
            draw_hint: "உங்கள் வயலின் ஒவ்வொரு மூலையையும் தொடவும்", corners: "{n} மூலைகள் குறிக்கப்பட்டன", undo: "திரும்பப் பெறு",
            clear: "மீண்டும் தொடங்கு", min_corners: "குறைந்தது 3 மூலைகளைக் குறிக்கவும்", acres_label: "{acres} ஏக்கர்",
            not_farm: "இந்த இடம் வயல் போலத் தெரியவில்லை.", seen_as: "செயற்கைக்கோளில் இது இப்படித் தெரிகிறது: {what}",
            mark_again: "வயலை மீண்டும் குறிக்கவும்", still_my_field: "இது என் வயல்தான் – தொடரவும்", change_crop: "பயிரை மாற்று",
            field_too_big: "இந்த எல்லை மிகப் பெரியது. உங்கள் வயலை மட்டும் குறிக்கவும்.",
            field_too_small: "இந்த எல்லை மிகச் சிறியது. வயலின் எல்லா மூலைகளையும் தொடவும்.",
            bad_field: "வயலின் குறைந்தது 3 மூலைகளைக் குறிக்கவும்.",
        },
        stress: { young: "செடிகள் சோதிக்க இன்னும் மிகவும் சிறியவை" },
        landcover: {
            built: "வீடுகள் அல்லது சாலைகள்", water: "நீர்", trees: "மரங்கள் அல்லது காடு", snow_and_ice: "பனி", crops: "வயல்",
            grass: "புல்", bare: "வெற்று நிலம்", shrub_and_scrub: "புதர்கள்", flooded_vegetation: "ஈர நிலம்",
        },
        check: {
            ok: "செயற்கைக்கோள் பார்த்ததுடன் பொருந்துகிறது", title_mismatch: "பயிரைச் சரிபார்க்கவும்", title_unsure: "இன்னும் உறுதியாகவில்லை",
            no_crop: "கடந்த 6 மாதங்களில் செயற்கைக்கோளுக்கு இங்கு கிட்டத்தட்ட பயிர் தெரியவில்லை.",
            season: "விண்வெளியில் தெரிந்த வளர்ச்சி காலம் {crop} உடன் பொருந்தவில்லை.",
            model: "விண்வெளியில் இந்த வயல் {other} போலத் தெரிகிறது.",
            green_now: "செயற்கைக்கோளுக்கு இங்கு இப்போது பச்சைப் பயிர் தெரிகிறது.",
            young: "செயற்கைக்கோள் உறுதிப்படுத்த இன்னும் சீக்கிரம். 3–4 வாரங்களில் மீண்டும் பார்க்கவும்.",
        },
        water: { field_total: "உங்கள் வயலுக்கு ({acres} ஏக்கர்): சுமார் {litres} லிட்டர்" },
    },
    mr: {
        ui: {
            which_crop: "तुमच्या शेतात कोणते पीक आहे?", ask_crop_why: "तुमचे पीक निवडा. मग आम्ही तुमच्या शेतासाठी पाण्याचा सल्ला देऊ.",
            loading_slow: "तुमच्या शेताची ताजी उपग्रह माहिती आणत आहोत. याला एक मिनिटापर्यंत वेळ लागू शकतो.",
            draw_hint: "तुमच्या शेताच्या प्रत्येक कोपऱ्यावर टॅप करा", corners: "{n} कोपरे खुणावले", undo: "मागे घ्या",
            clear: "पुन्हा सुरू करा", min_corners: "किमान 3 कोपरे खुणावा", acres_label: "{acres} एकर",
            not_farm: "ही जागा शेतासारखी दिसत नाही.", seen_as: "उपग्रहातून हे असे दिसते: {what}",
            mark_again: "शेत पुन्हा खुणावा", still_my_field: "हे माझेच शेत आहे – पुढे चला", change_crop: "पीक बदला",
            field_too_big: "ही हद्द खूप मोठी आहे. फक्त तुमचे शेत खुणावा.",
            field_too_small: "ही हद्द खूप लहान आहे. शेताच्या सर्व कोपऱ्यांवर टॅप करा.",
            bad_field: "कृपया शेताचे किमान 3 कोपरे खुणावा.",
        },
        stress: { young: "रोपे तपासण्यासाठी अजून खूप लहान आहेत" },
        landcover: {
            built: "घरे किंवा रस्ते", water: "पाणी", trees: "झाडे किंवा जंगल", snow_and_ice: "बर्फ", crops: "शेत",
            grass: "गवत", bare: "मोकळी जमीन", shrub_and_scrub: "झुडपे", flooded_vegetation: "ओली जमीन",
        },
        check: {
            ok: "उपग्रहाने पाहिलेल्याशी जुळते", title_mismatch: "कृपया पीक तपासा", title_unsure: "अजून खात्री नाही",
            no_crop: "मागील 6 महिन्यांत उपग्रहाला इथे जवळजवळ कोणतेही पीक दिसले नाही.",
            season: "अंतराळातून दिसलेला वाढीचा काळ {crop} शी जुळत नाही.",
            model: "अंतराळातून हे शेत {other} सारखे दिसते.",
            green_now: "उपग्रहाला इथे आत्ता हिरवे पीक दिसत आहे.",
            young: "उपग्रहाला खात्री करण्यासाठी अजून लवकर आहे. 3–4 आठवड्यांनी पुन्हा पाहा.",
        },
        water: { field_total: "तुमच्या शेतासाठी ({acres} एकर): सुमारे {litres} लिटर" },
    },
};

for (const [code, groups] of Object.entries(MORE)) {
    if (!STRINGS[code]) continue;
    for (const [group, texts] of Object.entries(groups)) {
        STRINGS[code][group] = { ...(STRINGS[code][group] || {}), ...texts };
    }
}