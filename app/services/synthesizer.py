"""
WeatherGPT - Ground-Truth Multilingual Synthesizer
Ministry of Earth Sciences (MoES / SIH26068)

Deterministically generates official administrative bulletins and TTS audio scripts
in English and Hindi (हिन्दी) without LLM hallucination risk.
"""

from typing import Dict, Any, Optional

_ODIA_DIGITS = str.maketrans("0123456789", "୦୧୨୩୪୫୬୭୮୯")

_ODIA_PLACE_MAP: Dict[str, str] = {
    "puri": "ପୁରୀ",
    "khordha": "ଖୋର୍ଦ୍ଧା",
    "khurda": "ଖୋର୍ଦ୍ଧା",
    "bhubaneswar": "ଭୁବନେଶ୍ୱର",
    "cuttack": "କଟକ",
    "balasore": "ବାଲେଶ୍ୱର",
    "baleshwar": "ବାଲେଶ୍ୱର",
    "bhadrak": "ଭଦ୍ରକ",
    "ganjam": "ଗଞ୍ଜାମ",
    "kendrapara": "କେନ୍ଦ୍ରାପଡ଼ା",
    "jagatsinghpur": "ଜଗତସିଂହପୁର",
    "jajpur": "ଯାଜପୁର",
    "sambalpur": "ସମ୍ବଲପୁର",
    "rourkela": "ରାଉରକେଲା",
    "berhampur": "ବ୍ରହ୍ମପୁର",
    "koraput": "କୋରାପୁଟ",
    "odisha": "ଓଡ଼ିଶା",
    "india": "ଭାରତ",
}


def _to_odia_digits(value: Any) -> str:
    """Convert ASCII digits in a string/number to native Odia Unicode digits (୦-୯)."""
    return str(value).translate(_ODIA_DIGITS)


def _to_odia_place(name: str) -> str:
    """Map known district/state names to native Odia Unicode script for accurate TTS pronunciation."""
    key = (name or "").strip().lower()
    return _ODIA_PLACE_MAP.get(key, name)

# Official WMO (World Meteorological Organization) Code Interpretations
WMO_INTERPRETATIONS: Dict[int, Dict[str, str]] = {
    0: {"en": "Clear sky", "hi": "साफ़ आसमान", "or": "ନିର୍ମଳ ଆକାଶ", "icon": "sun"},
    1: {"en": "Mainly clear", "hi": "मुख्य रूप से साफ़", "or": "ମୁଖ୍ୟତଃ ନିର୍ମଳ ଆକାଶ", "icon": "sun-cloud"},
    2: {"en": "Partly cloudy", "hi": "आंशिक रूप से बादलमय", "or": "ଆଂଶିକ ମେଘୁଆ", "icon": "cloud-sun"},
    3: {"en": "Overcast", "hi": "घने बादल", "or": "ଘନ ମେଘୁଆ", "icon": "cloud"},
    45: {"en": "Fog", "hi": "कोहरा", "or": "କୁହୁଡ଼ି", "icon": "fog"},
    48: {"en": "Depositing rime fog", "hi": "जमावदार कोहरा", "or": "ଘନ କୁହୁଡ଼ି", "icon": "fog"},
    51: {"en": "Light drizzle", "hi": "हल्की बूंदाबांदी", "or": "ହାଲୁକା ଝିପିଝିପି ବର୍ଷା", "icon": "drizzle"},
    53: {"en": "Moderate drizzle", "hi": "मध्यम बूंदाबांदी", "or": "ମଧ୍ୟମ ଝିପିଝିପି ବର୍ଷା", "icon": "drizzle"},
    55: {"en": "Dense drizzle", "hi": "सघन बूंदाबांदी", "or": "ଘନ ଝିପିଝିପି ବର୍ଷା", "icon": "drizzle"},
    61: {"en": "Slight rain", "hi": "हल्की वर्षा", "or": "ହାଲୁକା ବର୍ଷା", "icon": "rain-light"},
    63: {"en": "Moderate rain", "hi": "मध्यम वर्षा", "or": "ମଧ୍ୟମ ବର୍ଷା", "icon": "rain"},
    65: {"en": "Heavy rain", "hi": "भारी वर्षा", "or": "ପ୍ରବଳ ବର୍ଷା", "icon": "rain-heavy"},
    71: {"en": "Slight snow fall", "hi": "हल्का हिमपात", "or": "ହାଲୁକା ତୁଷାରପାତ", "icon": "snow"},
    73: {"en": "Moderate snow fall", "hi": "मध्यम हिमपात", "or": "ମଧ୍ୟମ ତୁଷାରପାତ", "icon": "snow"},
    75: {"en": "Heavy snow fall", "hi": "भारी हिमपात", "or": "ପ୍ରବଳ ତୁଷାରପାତ", "icon": "snow"},
    80: {"en": "Slight rain showers", "hi": "हल्की बौछारें", "or": "ହାଲୁକା ବର୍ଷା ଛିଟା", "icon": "showers"},
    81: {"en": "Moderate rain showers", "hi": "मध्यम बौछारें", "or": "ମଧ୍ୟମ ବର୍ଷା ଛିଟା", "icon": "showers"},
    82: {"en": "Violent rain showers", "hi": "तीव्र मूसलाधार बौछारें", "or": "ଅତି ପ୍ରବଳ ବର୍ଷା", "icon": "storm-heavy"},
    95: {"en": "Thunderstorm", "hi": "गरज के साथ तूफ़ान / तड़ित झंझा", "or": "ବଜ୍ରପାତ ସହ ଝଡ଼ବର୍ଷା", "icon": "thunder"},
    96: {"en": "Thunderstorm with slight hail", "hi": "ओलावृष्टि के साथ तूफ़ान", "or": "କୁଆପଥର ସହ ଝଡ଼ବର୍ଷା", "icon": "thunder-hail"},
    99: {"en": "Thunderstorm with heavy hail", "hi": "भारी ओलावृष्टि के साथ तीव्र तूफ़ान", "or": "ପ୍ରବଳ କୁଆପଥର ସହ ଘୂର୍ଣ୍ଣିଝଡ଼", "icon": "thunder-hail-heavy"},
}


def get_weather_description(weather_code: int, lang_code: str = "en") -> str:
    """Retrieve localized weather description from WMO interpretation table."""
    entry = WMO_INTERPRETATIONS.get(weather_code, WMO_INTERPRETATIONS[0])
    return entry.get(lang_code, entry.get("en", "Normal Sky"))


def synthesize_bulletin(
    location_data: Dict[str, Any],
    metrics: Dict[str, Any],
    hazard: Dict[str, Any],
    agro: Dict[str, Any],
    marine: Dict[str, Any],
    language: str = "en",
    urban: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Synthesize high-fidelity administrative bulletins and TTS audio scripts
    based strictly on deterministic meteorological ground truth.
    Dynamically switches between Marine directive (coastal) and Urban & Surface Transport advisory (inland).
    """
    lang = (language or "en").strip().lower()
    if lang in ["hi", "hi-in", "hindi"]:
        target_lang = "hi"
    elif lang in ["or", "or-in", "odia", "oriya"]:
        target_lang = "or"
    else:
        target_lang = "en"

    temp = metrics.get("temperature_c", 25.0)
    apparent_temp = metrics.get("apparent_temperature_c", 26.0)
    humidity = metrics.get("humidity_percent", 60)
    wind_spd = metrics.get("wind_speed_kmh", 10.0)
    wind_gusts = metrics.get("wind_gusts_kmh", wind_spd)
    wind_dir = metrics.get("wind_direction_deg", 0)
    precip = metrics.get("precipitation_mm", 0.0)
    daily_rain = metrics.get("daily_rain_total_mm", 0.0)
    weather_code = metrics.get("weather_code", 0)

    place_name = location_data.get("name", "Unknown Location")
    state_name = location_data.get("state", "India")
    is_coastal = bool(location_data.get("is_coastal", False))
    condition_text = get_weather_description(weather_code, target_lang)

    # 1. HINDI SYNTHESIS (हिन्दी)
    if target_lang == "hi":
        alert_title = hazard["title_hi"]
        alert_inst = hazard["instructions_hi"]
        agro_spray = agro["spraying_desc_hi"]
        agro_irr = agro["irrigation_hi"]
        agro_harv = agro.get("harvesting_hi", "")

        if is_coastal:
            marine_adv = marine.get("advisory_hi", "")
            marine_sea = marine.get("sea_state_hi", "")
            geo_section = (
                f"⚓ तटीय एवं मछुआरा सुरक्षा निर्देश:\n"
                f"  • समुद्र की स्थिति: {marine_sea}\n"
                f"  • दिशा-निर्देश: {marine_adv}\n"
            )
            geo_tts = f"मछुआरों के लिए निर्देश: {marine_adv}"
        else:
            u_data = urban or {}
            u_vis = u_data.get("visibility_hi", "सड़क दृश्यता सामान्य।")
            u_water = u_data.get("waterlogging_hi", "जलभराव का कोई ख़तरा नहीं।")
            u_wind = u_data.get("wind_safety_hi", "अवसंरचना एवं बिजली तार सुरक्षित।")
            u_heat = u_data.get("heat_stress_hi", "तापमान सामान्य।")
            geo_section = (
                f"🚦 शहरी एवं सड़क परिवहन / अवसंरचना सुरक्षा निर्देश (NDMA / MoRTH):\n"
                f"  • सड़क दृश्यता एवं यातायात: {u_vis}\n"
                f"  • जलभराव एवं अंडरपास स्थिति: {u_water}\n"
                f"  • बिजली तार एवं संरचना सुरक्षा: {u_wind}\n"
                f"  • लू / हीट-स्ट्रेस सावधानी: {u_heat}\n"
            )
            geo_tts = f"सड़क परिवहन सलाह: {u_vis} {u_water}"

        narrative = (
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  WeatherGPT — मौसम परामर्श एवं आपदा पूर्व-चेतावनी रिपोर्ट\n"
            f"  (IMD / NDMA Protocol Standard | SIH26068)\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"📍 वेधशाला केंद्र: {place_name} ({state_name})\n"
            f"🌡️ तापमान: {temp:.1f}°C (महसूस: {apparent_temp:.1f}°C) | 💧 सापेक्षिक आर्द्रता: {humidity}%\n"
            f"💨 स्थिर सतही पवन (10m): {wind_spd:.1f} km/h | तेज झोंके: {wind_gusts:.1f} km/h (दिशा: {wind_dir}°)\n"
            f"🌧️ 24 घंटे की कुल वर्षा: {daily_rain:.1f} mm (वर्तमान दर: {precip:.1f} mm/h)\n"
            f"☁️ वर्तमान वायुमंडलीय स्थिति: {condition_text}\n\n"
            f"🚨 आपदा चेतावनी स्तर: {alert_title}\n"
            f"📌 प्रशासनिक निर्देश: {alert_inst}\n\n"
            f"🌾 कृषि मौसम परामर्श (Agro-Advisory):\n"
            f"  • कीटनाशक एवं पोषण छिड़काव: {agro_spray}\n"
            f"  • सिंचाई एवं जल प्रबंधन: {agro_irr}\n"
            f"  • फसल कटाई एवं भंडारण: {agro_harv}\n\n"
            f"{geo_section}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"प्रमाणीकरण: WeatherGPT स्वायत्त निर्णय प्रणाली (IMD / NDMA Protocol Standard | SIH26068)"
        )

        tts_script = (
            f"{place_name} {state_name} के लिए WeatherGPT मौसम बुलेटिन। "
            f"वर्तमान तापमान {temp:.1f} डिग्री सेल्सियस है और स्थिति {condition_text} है। "
            f"स्थिर पवन {wind_spd:.1f} किलोमीटर प्रति घंटा और तेज झोंके {wind_gusts:.1f} किलोमीटर प्रति घंटा हैं। "
            f"24 घंटे की वर्षा {daily_rain:.1f} मिलीमीटर है। "
            f"आपदा चेतावनी स्तर {hazard['level']} है। {alert_inst} "
            f"कृषि सलाह: {agro_spray} {agro_harv} "
            f"{geo_tts}"
        )

    # 2. ODIA SYNTHESIS (ଓଡ଼ିଆ)
    elif target_lang == "or":
        level_upper = str(hazard.get("level", "GREEN")).upper()
        if level_upper == "RED":
            alert_title = "ଲାଲ ସତର୍କ ସୂଚନା (RED ALERT - ତୁରନ୍ତ ପଦକ୍ଷେପ ନିଅନ୍ତୁ)"
            alert_inst = (
                "ଅତ୍ୟନ୍ତ ଗୁରୁତର ପରିସ୍ଥିତି। ସମସ୍ତ ବାହ୍ୟ, କୃଷି ଏବଂ ବନ୍ଦର କାର୍ଯ୍ୟ ତୁରନ୍ତ ବନ୍ଦ କରନ୍ତୁ। "
                "ତଳିଆ ଅଞ୍ଚଳରୁ ସୁରକ୍ଷିତ ସ୍ଥାନ କିମ୍ବା ବାତ୍ୟା ଆଶ୍ରୟସ୍ଥଳୀକୁ ଯାଆନ୍ତୁ।"
            )
            alert_level_or = "ଲାଲ ସତର୍କ ସୂଚନା"
        elif level_upper == "ORANGE":
            alert_title = "କମଳା ସତର୍କ ସୂଚନା (ORANGE ALERT - ପ୍ରସ୍ତୁତ ରୁହନ୍ତୁ)"
            alert_inst = (
                "ଜୀବନ ଏବଂ ସମ୍ପତ୍ତି ପ୍ରତି ଗୁରୁତର ବିପଦ ରହିଛି। ଅତ୍ୟାବଶ୍ୟକ ଜରୁରୀକାଳୀନ ସାମଗ୍ରୀ ପ୍ରସ୍ତୁତ ରଖନ୍ତୁ, "
                "ଅନାବଶ୍ୟକ ଯାତ୍ରାରୁ ବିରତ ରୁହନ୍ତୁ ଏବଂ ପକ୍କା ଘରେ ସୁରକ୍ଷିତ ରୁହନ୍ତୁ।"
            )
            alert_level_or = "କମଳା ସତର୍କ ସୂଚନା"
        elif level_upper == "YELLOW":
            alert_title = "ହଳଦିଆ ସତର୍କ ସୂଚନା (YELLOW ALERT - ସତର୍କ ରୁହନ୍ତୁ)"
            alert_inst = (
                "ପାଣିପାଗ ସ୍ଥିତି ବିଗିଡ଼ିବାର ଆଶଙ୍କା ରହିଛି। ପାଣିପାଗ ବିଭାଗର ନିୟମିତ ସୂଚନା ଉପରେ ନଜର ରଖନ୍ତୁ। "
                "ଖୋଲା ସ୍ଥାନ କିମ୍ବା ଗଛ ତଳେ ଆଶ୍ରୟ ନିଅନ୍ତୁ ନାହିଁ।"
            )
            alert_level_or = "ହଳଦିଆ ସତର୍କ ସୂଚନା"
        else:
            alert_title = "ସବୁଜ ସତର୍କ ସୂଚନା (GREEN ALERT - ସାଧାରଣ ପାଣିପାଗ)"
            alert_inst = (
                "କୌଣସି ପ୍ରତିକୂଳ ପାଣିପାଗ ସତର୍କତା ନାହିଁ। ଦୈନନ୍ଦିନ କୃଷି, ସାମୁଦ୍ରିକ ଏବଂ ପରିବହନ କାର୍ଯ୍ୟ "
                "ସାଧାରଣ ଭାବରେ ସୁରକ୍ଷିତ ଭାବରେ ଜାରି ରହିପାରିବ।"
            )
            alert_level_or = "ସବୁଜ ସତର୍କ ସୂଚନା"

        # Conditional Agromet directives in Odia
        spray_status = str(agro.get("spraying_status", "OPTIMAL")).upper()
        if spray_status == "UNSAFE":
            agro_spray_or = (
                "କୀଟନାଶକ ସିଞ୍ଚନରୁ ବିରତ ରୁହନ୍ତୁ: ସକ୍ରିୟ ବର୍ଷା ଏବଂ ଅଧିକ ଆର୍ଦ୍ରତା କାରଣରୁ ଔଷଧ ଧୋଇଯିବାର ଆଶଙ୍କା ଅଛି; "
                "ପାଗ ଶୁଖିଲା ହେବା ପର୍ଯ୍ୟନ୍ତ ସିଞ୍ଚନ ସ୍ଥଗିତ ରଖନ୍ତୁ।"
            )
        elif spray_status == "CAUTION":
            agro_spray_or = (
                f"ସତର୍କତା (ପବନର ବେଗ {_to_odia_digits(f'{wind_spd:.1f}')} କିଲୋମିଟର ପ୍ରତି ଘଣ୍ଟା): ପବନ ଅଧିକ ଥିବାରୁ କୀଟନାଶକ ସିଞ୍ଚନ ସ୍ଥଗିତ ରଖନ୍ତୁ।"
            )
        else:
            agro_spray_or = (
                f"ଉପଯୁକ୍ତ ସମୟ (ପବନ {_to_odia_digits(f'{wind_spd:.1f}')} କିଲୋମିଟର ପ୍ରତି ଘଣ୍ଟା, ଶୁଖିଲା ପାଗ): କୀଟନାଶକ ଓ ପୋଷକ ତତ୍ତ୍ୱ ସିଞ୍ଚନ ପାଇଁ ଅନୁକୂଳ।"
            )

        if precip >= 10.0 or daily_rain >= 15.0:
            agro_irr_or = "କ୍ଷେତରେ ଜଳସେଚନ ତୁରନ୍ତ ବନ୍ଦ କରନ୍ତୁ ଏବଂ ଅତିରିକ୍ତ ଜଳ ନିଷ୍କାସନ ପାଇଁ ନାଳ ସଫା ରଖନ୍ତୁ।"
        elif temp >= 38.0:
            agro_irr_or = "ଅଧିକ ତାପମାତ୍ରା ଯୋଗୁଁ ସକାଳ କିମ୍ବା ସନ୍ଧ୍ୟା ସମୟରେ ହାଲୁକା ଜଳସେଚନ କରନ୍ତୁ।"
        else:
            agro_irr_or = "ମାଟିରେ ପର୍ଯ୍ୟାପ୍ତ ଆର୍ଦ୍ରତା ରହିଛି। ନିୟମିତ ବ୍ୟବଧାନରେ ସାଧାରଣ ଜଳସେଚନ ଜାରି ରଖନ୍ତୁ।"

        is_adverse_harvest_or = (
            level_upper in ["YELLOW", "ORANGE", "RED"]
            or precip > 0.0
            or daily_rain > 0.0
            or humidity > 80.0
            or wind_spd > 35.0
            or weather_code in [80, 81, 82, 95, 96, 99]
        )
        if is_adverse_harvest_or:
            agro_harv_or = (
                "ଫସଲ ଅମଳ ଏବଂ ଖରାରେ ଶୁଖାଇବାରୁ ସମ୍ପୂର୍ଣ୍ଣ ବିରତ ରୁହନ୍ତୁ: ଅଧିକ ଆର୍ଦ୍ରତା ଓ ଝଡ଼ବର୍ଷା ଆଶଙ୍କା ଥିବାରୁ "
                "ଅମଳ ହୋଇଥିବା ଫସଲକୁ ତୁରନ୍ତ ଜଳପ୍ରତିରୋଧୀ ପାଲରେ ଘୋଡ଼ାଇ ରଖନ୍ତୁ।"
            )
        else:
            agro_harv_or = "ଫସଲ ଅମଳ, ମଳା ଏବଂ ଖରାରେ ଶୁଖାଇବା ପାଇଁ ପାଗ ସମ୍ପୂର୍ଣ୍ଣ ଅନୁକୂଳ ରହିଛି।"

        # Conditional Coastal vs Inland directives in Odia
        if is_coastal:
            marine_status = str(marine.get("status", "SAFE")).upper()
            if marine_status in ["CRITICAL HAZARD", "WARNING"] or level_upper in ["RED", "ORANGE"]:
                marine_sea_or = f"ଅଶାନ୍ତ ସମୁଦ୍ର (ସ୍ଥିର ପବନ: {wind_spd:.1f} km/h, ଝଟକା ପବନ: {wind_gusts:.1f} km/h)"
                marine_adv_or = (
                    "ମତ୍ସ୍ୟଜୀବୀ ସତର୍କ ସୂଚନା: ଗୁରୁତର ପାଣିପାଗ ସତର୍କତା ଜାରି ହୋଇଥିବାରୁ ମତ୍ସ୍ୟଜୀବୀମାନେ ସମୁଦ୍ର ଭିତରକୁ ଯାଆନ୍ତୁ ନାହିଁ "
                    "ଏବଂ ଡଙ୍ଗାଗୁଡ଼ିକୁ ବନ୍ଦରରେ ସୁରକ୍ଷିତ ବାନ୍ଧି ରଖନ୍ତୁ।"
                )
            elif marine_status == "CAUTION" or level_upper == "YELLOW" or max(precip, daily_rain) > 10.0:
                marine_sea_or = f"ମଧ୍ୟମରୁ ଝଡ଼ବର୍ଷା ପରିସ୍ଥିତି (ସ୍ଥିର ପବନ: {wind_spd:.1f} km/h, ଝଟକା ପବନ: {wind_gusts:.1f} km/h)"
                marine_adv_or = (
                    "ସତର୍କତା ପରାମର୍ଶ: ଝଡ଼ବର୍ଷା ସୂଚନା ଉପରେ ନଜର ରଖନ୍ତୁ ଏବଂ ଉପକୂଳ ନିକଟରେ ରୁହନ୍ତୁ।"
                )
            else:
                marine_sea_or = f"ଶାନ୍ତ ସମୁଦ୍ର (ସ୍ଥିର ପବନ: {wind_spd:.1f} km/h, ଝଟକା ପବନ: {wind_gusts:.1f} km/h)"
                marine_adv_or = "ମାଛ ଧରିବା ପାଇଁ ସୁରକ୍ଷିତ। ସମୁଦ୍ର ଶାନ୍ତ ରହିଛି ଏବଂ ଉପକୂଳ ଓ ଗଭୀର ସମୁଦ୍ର କାର୍ଯ୍ୟ ପାଇଁ ପାଗ ଅନୁକୂଳ ଅଛି।"

            geo_section = (
                f"⚓ ଉପକୂଳବର୍ତ୍ତୀ ଓ ମତ୍ସ୍ୟଜୀବୀ ସୁରକ୍ଷା ନିର୍ଦ୍ଦେଶାବଳୀ (INCOIS / IMD):\n"
                f"  • ସମୁଦ୍ରର ସ୍ଥିତି: {marine_sea_or}\n"
                f"  • ସାମୁଦ୍ରିକ ନିର୍ଦ୍ଦେଶ: {marine_adv_or}\n"
            )
            geo_tts = f"ମତ୍ସ୍ୟଜୀବୀଙ୍କ ପାଇଁ ନିର୍ଦ୍ଦେଶ: {marine_adv_or}"
        else:
            max_rain_or = max(precip, daily_rain)
            if weather_code in [45, 48]:
                u_vis_or = "ଘନ କୁହୁଡ଼ି ଯୋଗୁଁ ରାସ୍ତା ଦୃଶ୍ୟମାନ କମ୍ ଅଛି। ଫଗ୍ ଲ୍ୟାମ୍ପ ବ୍ୟବହାର କରନ୍ତୁ ଏବଂ ଧୀରେ ଗାଡ଼ି ଚଳାନ୍ତୁ।"
            elif max_rain_or >= 35.5 or weather_code in [82, 95, 96, 99]:
                u_vis_or = "ପ୍ରବଳ ବର୍ଷା ଯୋଗୁଁ ରାସ୍ତାରେ ଦୃଶ୍ୟମାନ କମ୍ ଏବଂ ଖସଡ଼ା ପରିସ୍ଥିତି ରହିଛି। ଅନାବଶ୍ୟକ ଯାତ୍ରା ଟାଳନ୍ତୁ।"
            elif max_rain_or > 0.0:
                u_vis_or = f"ଓଦା ଏବଂ ଖସଡ଼ା ରାସ୍ତା (ବର୍ଷା: {max_rain_or:.1f} mm)। ମୋଡ଼ ଓ ଛକ ସ୍ଥାନରେ ସତର୍କତାର ସହ ଗାଡ଼ି ଚଳାନ୍ତୁ।"
            else:
                u_vis_or = "ରାସ୍ତା ଦୃଶ୍ୟମାନ ସ୍ୱାଭାବିକ ରହିଛି। ସଡ଼କ ପରିବହନ ସୁରୁଖୁରୁରେ ଚାଲିଛି।"

            if max_rain_or >= 15.5:
                u_water_or = "ତଳିଆ ଅଞ୍ଚଳ ଏବଂ ଅଣ୍ଡରପାସରେ ଜଳବନ୍ଦୀ ଆଶଙ୍କା ରହିଛି। ବିକଳ୍ପ ରାସ୍ତା ବ୍ୟବହାର କରନ୍ତୁ।"
            else:
                u_water_or = "ଜଳବନ୍ଦୀର କୌଣସି ଆଶଙ୍କା ନାହିଁ। ସହରୀ ଡ୍ରେନେଜ୍ ବ୍ୟବସ୍ଥା ସ୍ୱାଭାବିକ ଅଛି।"

            if wind_gusts >= 35.0 or wind_spd >= 25.0:
                u_wind_or = f"ଝଟକା ପବନ ({wind_gusts:.1f} km/h) ଯୋଗୁଁ ବିଜୁଳି ଖୁଣ୍ଟ ଓ ଦୁର୍ବଳ ଗଛଠାରୁ ଦୂରରେ ରୁହନ୍ତୁ।"
            else:
                u_wind_or = f"ପବନ ସ୍ଥିତି ସ୍ୱାଭାବିକ ({wind_spd:.1f} km/h)। ବିଜୁଳି ତାର ଓ ଭିତ୍ତିଭୂମି ସୁରକ୍ଷିତ ଅଛି।"

            geo_section = (
                f"🚦 ସହରୀ ଓ ସଡ଼କ ପରିବହନ / ଭିତ୍ତିଭୂମି ସୁରକ୍ଷା ପରାମର୍ଶ (NDMA / MoRTH):\n"
                f"  • ରାସ୍ତା ଦୃଶ୍ୟମାନ ଓ ଯାତାୟାତ: {u_vis_or}\n"
                f"  • ଜଳବନ୍ଦୀ ଓ ନିଷ୍କାସନ ସ୍ଥିତି: {u_water_or}\n"
                f"  • ବିଜୁଳି ତାର ଓ ପବନ ସୁରକ୍ଷା: {u_wind_or}\n"
            )
            geo_tts = f"ସଡ଼କ ପରିବହନ ସତର୍କତା: {u_vis_or} {u_water_or}"

        narrative = (
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  WeatherGPT — ପାଣିପାଗ ପରାମର୍ଶ ଏବଂ ବିପର୍ଯ୍ୟୟ ସତର୍କ ସୂଚନା\n"
            f"  (IMD / NDMA Protocol Standard | SIH26068)\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"📍 ଜିଲ୍ଲା / ପାଣିପାଗ କେନ୍ଦ୍ର: {place_name} ({state_name})\n"
            f"🌡️ ତାପମାତ୍ରା: {temp:.1f}°C (ଅନୁଭୂତ: {apparent_temp:.1f}°C) | 💧 ଆର୍ଦ୍ରତା: {humidity}%\n"
            f"💨 ସ୍ଥିର ପବନ (10m): {wind_spd:.1f} km/h | ଝଟକା ପବନ: {wind_gusts:.1f} km/h (ଦିଗ: {wind_dir}°)\n"
            f"🌧️ ୨୪ ଘଣ୍ଟାର ମୋଟ ବର୍ଷା: {daily_rain:.1f} mm (ବର୍ତ୍ତମାନ ହାର: {precip:.1f} mm/h)\n"
            f"☁️ ଆକାଶର ସ୍ଥିତି: {condition_text}\n\n"
            f"🚨 ସତର୍କ ସୂଚନା ସ୍ତର: {alert_title}\n"
            f"📌 ଜରୁରୀ ନିର୍ଦ୍ଦେଶାବଳୀ: {alert_inst}\n\n"
            f"🌾 କୃଷି ପାଣିପାଗ ପରାମର୍ଶ (GKMS / ICAR):\n"
            f"  • କୀଟନାଶକ ସିଞ୍ଚନ: {agro_spray_or}\n"
            f"  • ଜଳସେଚନ ପରିଚାଳନା: {agro_irr_or}\n"
            f"  • ଫସଲ ଅମଳ ଓ ସଂରକ୍ଷଣ: {agro_harv_or}\n\n"
            f"{geo_section}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"ପ୍ରମାଣୀକରଣ: WeatherGPT ନିଷ୍ପତ୍ତି ସହାୟତା ପ୍ରଣାଳୀ (IMD / NDMA Protocol Standard | SIH26068)"
        )

        place_or = _to_odia_place(place_name)
        state_or = _to_odia_place(state_name)

        tts_script = (
            f"{place_or}, {state_or} ପାଇଁ ୱେଦର ଜିପିଟି ପାଣିପାଗ ସତର୍କ ସୂଚନା । "
            f"ବର୍ତ୍ତମାନର ତାପମାତ୍ରା {_to_odia_digits(f'{temp:.1f}')} ଡିଗ୍ରୀ ସେଲସିୟସ୍ ଏବଂ ପାଗ {condition_text} ରହିଛି । "
            f"ପବନର ବେଗ ଘଣ୍ଟା ପ୍ରତି {_to_odia_digits(f'{wind_spd:.1f}')} କିଲୋମିଟର ଏବଂ ଝଟକା ପବନ {_to_odia_digits(f'{wind_gusts:.1f}')} କିଲୋମିଟର ରହିଛି । "
            f"ଗତ ୨୪ ଘଣ୍ଟାରେ {_to_odia_digits(f'{daily_rain:.1f}')} ମିଲିମିଟର ବର୍ଷା ରେକର୍ଡ କରାଯାଇଛି । "
            f"ସତର୍କ ସୂଚନା ସ୍ତର ହେଉଛି {alert_level_or} । {alert_inst} "
            f"କୃଷି ପରାମର୍ଶ: {agro_spray_or} {agro_harv_or} "
            f"{geo_tts}"
        )

    # 3. ENGLISH SYNTHESIS (Official Standard)
    else:
        alert_title = hazard["title_en"]
        alert_inst = hazard["instructions_en"]
        agro_spray = agro["spraying_desc_en"]
        agro_irr = agro["irrigation_en"]
        agro_harv = agro.get("harvesting_en", "")

        if is_coastal:
            marine_adv = marine.get("advisory_en", "")
            marine_sea = marine.get("sea_state_en", "")
            geo_section = (
                f"⚓ Marine & Fishermen Directive (INCOIS / IMD Protocol):\n"
                f"  • Sea State: {marine_sea}\n"
                f"  • Maritime Clearance: {marine_adv}\n"
            )
            geo_tts = f"Marine directive: {marine_adv}"
        else:
            u_data = urban or {}
            u_vis = u_data.get("visibility_en", "Optimal road visibility.")
            u_water = u_data.get("waterlogging_en", "Zero waterlogging hazard detected.")
            u_wind = u_data.get("wind_safety_en", "Stable wind profile.")
            u_heat = u_data.get("heat_stress_en", "Thermal conditions within comfortable thresholds.")
            geo_section = (
                f"🚦 Urban & Surface Transport / Infrastructure Advisory (NDMA / MoRTH Protocol):\n"
                f"  • Road Visibility & Transit: {u_vis}\n"
                f"  • Waterlogging & Underpasses: {u_water}\n"
                f"  • Power-Line & Wind Safety: {u_wind}\n"
                f"  • Heat-Stress Precautions: {u_heat}\n"
            )
            geo_tts = f"Surface transport directive: {u_vis} {u_water}"

        narrative = (
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  WeatherGPT — Meteorological Advisory & Decision Support System\n"
            f"  (IMD / NDMA Protocol Standard | SIH26068)\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"📍 Observatory Station: {place_name}, {state_name}\n"
            f"🌡️ Surface Temp: {temp:.1f}°C (Feels Like: {apparent_temp:.1f}°C) | 💧 Relative Humidity: {humidity}%\n"
            f"💨 Sustained Wind (10m): {wind_spd:.1f} km/h | Peak Gusts: {wind_gusts:.1f} km/h (Azimuth: {wind_dir}°)\n"
            f"🌧️ 24h Cumulative Rain: {daily_rain:.1f} mm (Current Rate: {precip:.1f} mm/h)\n"
            f"☁️ Sky Condition: {condition_text}\n\n"
            f"🚨 Disaster Alert Status: {alert_title}\n"
            f"📌 Operational Directive: {alert_inst}\n\n"
            f"🌾 Agro-Meteorological Advisory (GKMS / ICAR Protocol):\n"
            f"  • Foliar/Pesticide Spray Window: {agro_spray}\n"
            f"  • Irrigation & Soil Drainage: {agro_irr}\n"
            f"  • Crop Harvest & Protection: {agro_harv}\n\n"
            f"{geo_section}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"Authority: WeatherGPT Decision Support Prototype (IMD / NDMA Protocol Standard | SIH26068)"
        )

        tts_script = (
            f"Official WeatherGPT meteorological bulletin for {place_name}, {state_name}. "
            f"Current surface temperature is {temp:.1f} degrees Celsius with {condition_text}. "
            f"Sustained wind is {wind_spd:.1f} kilometers per hour with peak gusts up to {wind_gusts:.1f} kilometers per hour. "
            f"24-hour cumulative rainfall is {daily_rain:.1f} millimeters. "
            f"Disaster alert level is {hazard['level']}. {alert_inst} "
            f"Agricultural directive: {agro_spray} {agro_harv} "
            f"{geo_tts}"
        )

    return {
        "language": target_lang,
        "condition_text": condition_text,
        "narrative": narrative,
        "tts_script": tts_script,
        "alert_title": alert_title,
        "alert_instructions": alert_inst
    }
