"""
Texts for the farmer's daily water message (phone notification), in the app's 6 languages.
Same wording as the app (frontend/src/i18n/strings.js and forecast_strings.js) so the message and the report agree.
"""
TEXT = {
    "en": {"none": "No water needed now", "soon": "Give water in {days} days", "now": "Give water now",
           "urgent": "Give water today – urgent", "wait_rain": "Rain is coming (about {rain} mm). Wait before watering",
           "amount": "About {cm} cm of water (≈ {litres} litres per acre)", "open": "Tap to see your field report"},
    "hi": {"none": "अभी पानी की ज़रूरत नहीं", "soon": "{days} दिन में पानी दें", "now": "अभी पानी दें",
           "urgent": "आज ही पानी दें – ज़रूरी", "wait_rain": "बारिश आने वाली है (लगभग {rain} मिमी)। पानी देने से पहले रुकें",
           "amount": "लगभग {cm} सेमी पानी (≈ {litres} लीटर प्रति एकड़)", "open": "अपने खेत की रिपोर्ट देखने के लिए दबाएँ"},
    "kn": {"none": "ಈಗ ನೀರು ಬೇಕಿಲ್ಲ", "soon": "{days} ದಿನದಲ್ಲಿ ನೀರು ಕೊಡಿ", "now": "ಈಗ ನೀರು ಕೊಡಿ",
           "urgent": "ಇಂದೇ ನೀರು ಕೊಡಿ – ತುರ್ತು", "wait_rain": "ಮಳೆ ಬರಲಿದೆ (ಸುಮಾರು {rain} ಮಿಮೀ). ನೀರು ಕೊಡುವ ಮೊದಲು ಕಾಯಿರಿ",
           "amount": "ಸುಮಾರು {cm} ಸೆಂ.ಮೀ. ನೀರು (≈ ಎಕರೆಗೆ {litres} ಲೀಟರ್)", "open": "ನಿಮ್ಮ ಹೊಲದ ವರದಿ ನೋಡಲು ಒತ್ತಿ"},
    "te": {"none": "ఇప్పుడు నీరు అవసరం లేదు", "soon": "{days} రోజుల్లో నీరు పెట్టండి", "now": "ఇప్పుడే నీరు పెట్టండి",
           "urgent": "ఈ రోజే నీరు పెట్టండి – అత్యవసరం",
           "wait_rain": "వర్షం రాబోతోంది (సుమారు {rain} మి.మీ). నీరు పెట్టే ముందు ఆగండి",
           "amount": "సుమారు {cm} సెం.మీ. నీరు (≈ ఎకరానికి {litres} లీటర్లు)", "open": "మీ పొలం నివేదిక చూడటానికి నొక్కండి"},
    "ta": {"none": "இப்போது நீர் தேவையில்லை", "soon": "{days} நாளில் நீர் பாய்ச்சவும்", "now": "இப்போதே நீர் பாய்ச்சவும்",
           "urgent": "இன்றே நீர் பாய்ச்சவும் – அவசரம்",
           "wait_rain": "மழை வருகிறது (சுமார் {rain} மி.மீ). தண்ணீர் பாய்ச்சும் முன் காத்திருங்கள்",
           "amount": "சுமார் {cm} செ.மீ. நீர் (≈ ஏக்கருக்கு {litres} லிட்டர்)", "open": "உங்கள் வயல் அறிக்கையைப் பார்க்க அழுத்தவும்"},
    "mr": {"none": "आता पाण्याची गरज नाही", "soon": "{days} दिवसांत पाणी द्या", "now": "आताच पाणी द्या",
           "urgent": "आजच पाणी द्या – तातडीचे", "wait_rain": "पाऊस येणार आहे (सुमारे {rain} मिमी). पाणी देण्यापूर्वी थांबा",
           "amount": "सुमारे {cm} सेमी पाणी (≈ एकरी {litres} लिटर)", "open": "तुमच्या शेताचा अहवाल पाहण्यासाठी दाबा"},
}

ACTION = {"now", "urgent", "wait_rain"}      # advice the farmer must act on today


def advice_key(water):
    """Same choice as the report page. None when no message makes sense (pond crops, unknown)."""
    if water.get("wait_for_rain"):
        return "wait_rain"
    name = water.get("name")
    if name == "soon" and (water.get("days_to_next") or 0) <= 0:
        return "now"
    return name if name in ("none", "soon", "now", "urgent") else None


def message(water, lang):
    """-> (advice key, text lines) for the notification body."""
    texts = TEXT.get(lang) or TEXT["en"]
    key = advice_key(water)
    if key is None:
        return None, []
    lines = [texts[key].format(days=water.get("days_to_next"), rain=round(water.get("rain_expected_mm") or 0))]
    if key in ("now", "urgent") and water.get("apply_cm"):
        lines.append(texts["amount"].format(cm=water["apply_cm"], litres=f"{round(water.get('litres_per_acre') or 0):,}"))
    lines.append(texts["open"])
    return key, lines
