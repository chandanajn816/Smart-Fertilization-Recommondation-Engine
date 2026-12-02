# -*- coding: utf-8 -*-
"""
Multilingual dictionary for plant, fruit, vegetable, crop, and nut identification results.
Supports:
  - en: English
  - kn: Kannada (ಕನ್ನಡ)
  - te: Telugu (తెలుగు)
  - hi: Hindi (हिन्दी)
Scientific names are always preserved unchanged.
"""

PLANT_NAME_TRANSLATIONS = {
    # Agricultural Crops
    "Maize": {"en": "Maize", "kn": "ಮೆಕ್ಕೆಜೋಳ", "te": "మొక్కజొన్న", "hi": "मक्का"},
    "Corn": {"en": "Corn (Maize)", "kn": "ಮೆಕ್ಕೆಜೋಳ", "te": "మొక్కజొన్న", "hi": "मक्का"},
    "Rice": {"en": "Rice", "kn": "ಭತ್ತ", "te": "వరి", "hi": "धान"},
    "Paddy": {"en": "Paddy", "kn": "ಭತ್ತ", "te": "వరి", "hi": "धान"},
    "Wheat": {"en": "Wheat", "kn": "ಗೋಧಿ", "te": "గోధుమ", "hi": "गेहूँ"},
    "Barley": {"en": "Barley", "kn": "ಬಾರ್ಲಿ", "te": "బార్లీ", "hi": "जौ"},
    "Soybean": {"en": "Soybean", "kn": "ಸೋಯಾಬೀನ್", "te": "సోయాబీన్", "hi": "सोयाबीन"},
    "Sugarcane": {"en": "Sugarcane", "kn": "ಕಬ್ಬು", "te": "చెరకు", "hi": "गन्ना"},
    "Cotton": {"en": "Cotton", "kn": "ಹತ್ತಿ", "te": "పత్తి", "hi": "कपास"},
    "Turmeric": {"en": "Turmeric", "kn": "ಅರಿಶಿನ", "te": "పసుపు", "hi": "हल्दी"},
    "Pigeon Pea": {"en": "Pigeon Pea", "kn": "ತೊಗರಿ", "te": "కందులు", "hi": "अरहर / तूर"},
    "Finger Millet": {"en": "Finger Millet (Ragi)", "kn": "ರಾಗಿ", "te": "రాగులు", "hi": "रागी / मंडुआ"},
    "Peas": {"en": "Peas", "kn": "ಬಟಾಣಿ", "te": "బఠాణీలు", "hi": "मटर"},
    "Groundnut": {"en": "Groundnut", "kn": "ಕಡಲೆಕಾಯಿ", "te": "వేరుశనగ", "hi": "मूंगफली"},
    "Peanut": {"en": "Peanut", "kn": "ಕಡಲೆಕಾಯಿ", "te": "వేరుశనగ", "hi": "मूंगफली"},
    "Mustard": {"en": "Mustard", "kn": "ಸಾಸಿವೆ", "te": "ఆవాలు", "hi": "सरसों"},
    "Sunflower": {"en": "Sunflower", "kn": "ಸೂರ್ಯಕಾಂತಿ", "te": "పొద్దుతిరుగుడు", "hi": "सूरजमुखी"},
    "Chickpea": {"en": "Chickpea", "kn": "ಕಡಲೆ", "te": "శనగలు", "hi": "चना"},
    "Green Gram": {"en": "Green Gram", "kn": "ಹೆಸರುಕಾಳು", "te": "పెసలు", "hi": "मूंग"},
    "Black Gram": {"en": "Black Gram", "kn": "ಉದ್ದಿನ ಬೇಳೆ", "te": "మినుములు", "hi": "उड़द"},
    "Tobacco": {"en": "Tobacco", "kn": "ತಂಬಾಕು", "te": "పొగాకు", "hi": "तंबाकू"},
    "Tea": {"en": "Tea", "kn": "ಚಹಾ", "te": "తేయాకు", "hi": "चाय"},
    "Coffee": {"en": "Coffee", "kn": "ಕಾಫಿ", "te": "కాఫీ", "hi": "कॉफ़ी"},
    "Coconut": {"en": "Coconut", "kn": "ತೆಂಗಿನಕಾಯಿ", "te": "కొబ్బరి", "hi": "नारियल"},

    # Nuts & Dry Fruits
    "Almond": {"en": "Almond", "kn": "ಬಾದಾಮಿ", "te": "బాదం", "hi": "बादाम"},
    "Almonds": {"en": "Almond", "kn": "ಬಾದಾಮಿ", "te": "బాదం", "hi": "बादाम"},
    "Cashew": {"en": "Cashew", "kn": "ಗೋಡಂಬಿ", "te": "జీడిపప్పు", "hi": "काजू"},
    "Walnut": {"en": "Walnut", "kn": "ಅಕ್ರೋಟು", "te": "వాల్‌నట్", "hi": "अखरोट"},
    "Hazelnut": {"en": "Hazelnut", "kn": "ಹೇಜಲ್‌ನಟ್", "te": "హాజెల్‌నట్", "hi": "हेज़लनट"},
    "Chestnut": {"en": "Chestnut", "kn": "ಚೆಸ್ಟ್‌ನಟ್", "te": "చెస్ట్‌నట్", "hi": "शाहबलूत"},
    "Pistachio": {"en": "Pistachio", "kn": "ಪಿಸ್ತಾ", "te": "పిస్తా", "hi": "पिस्ता"},

    # Fruits
    "Apple": {"en": "Apple", "kn": "ಸೇಬು", "te": "ఆపిల్", "hi": "सेब"},
    "Banana": {"en": "Banana", "kn": "ಬಾಳೆಹಣ್ಣು", "te": "అరటిపండు", "hi": "केला"},
    "Mango": {"en": "Mango", "kn": "ಮಾವು", "te": "మామిడి", "hi": "आम"},
    "Grapes": {"en": "Grapes", "kn": "ದ್ರಾಕ್ಷಿ", "te": "ద్రాక్ష", "hi": "अंगूर"},
    "Grape": {"en": "Grape", "kn": "ದ್ರಾಕ್ಷಿ", "te": "ద్రాక్ష", "hi": "अंगूर"},
    "Orange": {"en": "Orange", "kn": "ಕಿತ್ತಳೆ", "te": "నారింజ", "hi": "संतरा"},
    "Pineapple": {"en": "Pineapple", "kn": "ಅನಾನಸ್", "te": "అనాసపండు", "hi": "अनानास"},
    "Pomegranate": {"en": "Pomegranate", "kn": "ದಾಳಿಂಬೆ", "te": "దానిమ్మ", "hi": "अनार"},
    "Watermelon": {"en": "Watermelon", "kn": "ಕಲ್ಲಂಗಡಿ", "te": "పుచ్చకాయ", "hi": "तरबूज"},
    "Lemon": {"en": "Lemon", "kn": "ನಿಂಬೆಹಣ್ಣು", "te": "నిమ్మకాయ", "hi": "नींबू"},
    "Lime": {"en": "Lime", "kn": "ನಿಂಬೆಹಣ್ಣು", "te": "నిమ్మకాయ", "hi": "नींबू"},
    "Pear": {"en": "Pear", "kn": "ಪೇರು ಹಣ್ಣು", "te": "బేరిపండు", "hi": "नाशपाती"},
    "Kiwi": {"en": "Kiwi", "kn": "ಕಿವಿ ಹಣ್ಣು", "te": "కివి పండు", "hi": "कीवी"},
    "Strawberry": {"en": "Strawberry", "kn": "ಸ್ಟ್ರಾಬೆರಿ", "te": "స్ట్రాబెర్రీ", "hi": "स्ट्रॉबेरी"},
    "Papaya": {"en": "Papaya", "kn": "ಪಪ್ಪಾಯಿ", "te": "బొప్పాయి", "hi": "पपीता"},
    "Guava": {"en": "Guava", "kn": "ಸೀಬೆಹಣ್ಣು", "te": "జామపండు", "hi": "अमरूद"},
    "Jackfruit": {"en": "Jackfruit", "kn": "ಹಲಸಿನ ಹಣ್ಣು", "te": "పనసపండు", "hi": "कटहल"},
    "Peach": {"en": "Peach", "kn": "ಪೀಚ್ ಹಣ್ಣು", "te": "పీచ్ పండు", "hi": "आड़ू"},
    "Cherry": {"en": "Cherry", "kn": "ಚೆರ್ರಿ", "te": "చెర్రీ", "hi": "चेरी"},
    "Avocado": {"en": "Avocado", "kn": "ಆವಕಾಡೊ", "te": "అవకాడో", "hi": "एवोकाडो"},
    "Blueberry": {"en": "Blueberry", "kn": "ಬ್ಲೂಬೆರಿ", "te": "బ్లూబెర్రీ", "hi": "ब्लूबेरी"},
    "Plum": {"en": "Plum", "kn": "ಪ್ಲಮ್ ಹಣ್ಣು", "te": "ప్లమ్ పండు", "hi": "आलूबुखारा"},
    "Dates": {"en": "Dates", "kn": "ಖರ್ಜೂರ", "te": "ఖర్జూరం", "hi": "खजूर"},
    "Fig": {"en": "Fig", "kn": "ಅಂಜೂರ", "te": "అత్తిపండు", "hi": "अंजीर"},
    "Lychee": {"en": "Lychee", "kn": "ಲಿಚ್ಚಿ", "te": "లీచీ", "hi": "लीची"},
    "Raspberry": {"en": "Raspberry", "kn": "ರಾಸ್ಪ್‌ಬೆರಿ", "te": "రాస్ప్‌బెర్రీ", "hi": "रसभरी"},

    # Vegetables
    "Tomato": {"en": "Tomato", "kn": "ಟೊಮೇಟೊ", "te": "టమాటా", "hi": "टमाटर"},
    "Potato": {"en": "Potato", "kn": "ಆಲೂಗಡ್ಡೆ", "te": "బంగాళాదుంప", "hi": "आलू"},
    "Sweet Potato": {"en": "Sweet Potato", "kn": "ಗೆಣಸು", "te": "చిలగడదుంప", "hi": "शकरकंद"},
    "Onion": {"en": "Onion", "kn": "ಈರುಳ್ಳಿ", "te": "ఉల్లిపాయ", "hi": "प्याज़"},
    "Carrot": {"en": "Carrot", "kn": "ಕ್ಯಾರೆಟ್", "te": "క్యారెట్", "hi": "गाजर"},
    "Cabbage": {"en": "Cabbage", "kn": "ಎಲೆಕೋಸು", "te": "క్యాబేజీ", "hi": "पत्तागोभी"},
    "Wild cabbage": {"en": "Cabbage", "kn": "ಎಲೆಕೋಸು", "te": "క్యాబేజీ", "hi": "पत्तागोभी"},
    "Kale": {"en": "Kale", "kn": "ಕೇಲ್ ಸೊಪ್ಪು", "te": "కేల్ ఆకుకూర", "hi": "केल"},
    "Broccoli": {"en": "Broccoli", "kn": "ಬ್ರೊಕೊಲಿ", "te": "బ్రోకలీ", "hi": "ब्रोकली"},
    "Cauliflower": {"en": "Cauliflower", "kn": "ಹೂಕೋಸು", "te": "కాలీఫ్లవర్", "hi": "फूलगोभी"},
    "Cucumber": {"en": "Cucumber", "kn": "ಸೌತೆಕಾಯಿ", "te": "దోసకాయ", "hi": "खीरा"},
    "Eggplant": {"en": "Eggplant (Brinjal)", "kn": "ಬದನೆಕಾಯಿ", "te": "వంకాయ", "hi": "बैंगन"},
    "Brinjal": {"en": "Brinjal", "kn": "ಬದನೆಕಾಯಿ", "te": "వంకాయ", "hi": "बैंगन"},
    "Bell Pepper": {"en": "Bell Pepper (Capsicum)", "kn": "ದೊಣ್ಣೆ ಮೆಣಸಿನಕಾಯಿ", "te": "క్యాప్సికమ్", "hi": "शिमला मिर्च"},
    "Capsicum": {"en": "Capsicum", "kn": "ದೊಣ್ಣೆ ಮೆಣಸಿನಕಾಯಿ", "te": "క్యాప్సికమ్", "hi": "शिमला मिर्च"},
    "Chilli Pepper": {"en": "Chilli Pepper", "kn": "ಮೆಣಸಿನಕಾಯಿ", "te": "మిరపకాయ", "hi": "मिर्च"},
    "Chilli": {"en": "Chilli", "kn": "ಮೆಣಸಿನಕಾಯಿ", "te": "మిరపకాయ", "hi": "मिर्च"},
    "Garlic": {"en": "Garlic", "kn": "ಬೆಳ್ಳುಳ್ಳಿ", "te": "వెల్లుల్లి", "hi": "लहसुन"},
    "Ginger": {"en": "Ginger", "kn": "ಶುಂಠಿ", "te": "అల్లం", "hi": "अदरक"},
    "Spinach": {"en": "Spinach", "kn": "ಪಾಲಕ್ ಸೊಪ್ಪು", "te": "పాలకూర", "hi": "पालक"},
    "Beetroot": {"en": "Beetroot", "kn": "ಬೀಟ್‌ರೂಟ್", "te": "బీట్‌రూట్", "hi": "चुकंदर"},
    "Radish": {"en": "Radish", "kn": "ಮೂಲಂಗಿ", "te": "ముల్లంగి", "hi": "मूली"},
    "Squash": {"en": "Squash", "kn": "ಕುಂಬಳಕಾಯಿ", "te": "గుమ్మడికాయ", "hi": "स्क्वैश / कद्दू"},
    "Turnip": {"en": "Turnip", "kn": "ಟರ್ನಿಪ್", "te": "టర్నిప్", "hi": "शलजम"},
    "Okra": {"en": "Okra", "kn": "ಬೆಂಡೆಕಾಯಿ", "te": "బెండకాయ", "hi": "भिंडी"},
    "Pumpkin": {"en": "Pumpkin", "kn": "ಕುಂಬಳಕಾಯಿ", "te": "గుమ్మడికాయ", "hi": "कद्दू"},
    "Lettuce": {"en": "Lettuce", "kn": "ಲೆಟಿಸ್ ಸೊಪ್ಪು", "te": "లెట్యూస్", "hi": "सलाद पत्ता"},
    "Coriander": {"en": "Coriander", "kn": "ಕೊತ್ತಂಬರಿ", "te": "కొత్తిమీర", "hi": "धनिया"},
    "Mint": {"en": "Mint", "kn": "ಪುದೀನ", "te": "పుదీనా", "hi": "पुदीना"},
    "Neem": {"en": "Neem", "kn": "ಬೇವು", "te": "వేప", "hi": "नीम"},
    "Holy Basil": {"en": "Holy Basil (Tulsi)", "kn": "ತುಳಸಿ", "te": "తులసి", "hi": "तुलसी"},
    "Rose": {"en": "Rose", "kn": "ಗುಲಾಬಿ", "te": "గులాబీ", "hi": "गुलाब"},
    "Hibiscus": {"en": "Hibiscus", "kn": "ದಾಸವಾಳ", "te": "మందార", "hi": "गुड़हल"},
}

SCIENTIFIC_TO_COMMON_KEY = {
    "prunus dulcis": "Almond",
    "anacardium occidentale": "Cashew",
    "juglans regia": "Walnut",
    "corylus avellana": "Hazelnut",
    "castanea": "Chestnut",
    "zea mays": "Maize",
    "oryza sativa": "Rice",
    "triticum aestivum": "Wheat",
    "glycine max": "Soybean",
    "saccharum officinarum": "Sugarcane",
    "gossypium hirsutum": "Cotton",
    "curcuma longa": "Turmeric",
    "cajanus cajan": "Pigeon Pea",
    "eleusine coracana": "Finger Millet",
    "pisum sativum": "Peas",
    "malus domestica": "Apple",
    "musa acuminata": "Banana",
    "mangifera indica": "Mango",
    "vitis vinifera": "Grapes",
    "citrus sinensis": "Orange",
    "ananas comosus": "Pineapple",
    "punica granatum": "Pomegranate",
    "citrullus lanatus": "Watermelon",
    "citrus limon": "Lemon",
    "pyrus communis": "Pear",
    "actinidia deliciosa": "Kiwi",
    "fragaria": "Strawberry",
    "persea americana": "Avocado",
    "vaccinium": "Blueberry",
    "prunus avium": "Cherry",
    "prunus persica": "Peach",
    "prunus domestica": "Plum",
    "phoenix dactylifera": "Dates",
    "ficus carica": "Fig",
    "litchi chinensis": "Lychee",
    "rubus idaeus": "Raspberry",
    "solanum lycopersicum": "Tomato",
    "solanum tuberosum": "Potato",
    "ipomoea batatas": "Sweet Potato",
    "allium cepa": "Onion",
    "daucus carota": "Carrot",
    "brassica oleracea": "Cabbage",
    "cucumis sativus": "Cucumber",
    "solanum melongena": "Eggplant",
    "capsicum annuum": "Bell Pepper",
    "capsicum frutescens": "Chilli Pepper",
    "allium sativum": "Garlic",
    "zingiber officinale": "Ginger",
    "spinacia oleracea": "Spinach",
    "beta vulgaris": "Beetroot",
    "raphanus sativus": "Radish",
    "cucurbita": "Squash",
    "arachis hypogaea": "Groundnut",
    "carica papaya": "Papaya",
    "psidium guajava": "Guava",
    "cocos nucifera": "Coconut",
    "abelmoschus esculentus": "Okra",
    "azadirachta indica": "Neem",
    "ocimum tenuiflorum": "Holy Basil",
}

CATEGORY_TRANSLATIONS = {
    "Agricultural Crop": {
        "en": "Agricultural Crop",
        "kn": "ಕೃಷಿ ಬೆಳೆ",
        "te": "వ్యవసాయ పంట",
        "hi": "कृषि फसल",
    },
    "Fruit": {
        "en": "Fruit",
        "kn": "ಹಣ್ಣು",
        "te": "పండు",
        "hi": "फल",
    },
    "Vegetable": {
        "en": "Vegetable",
        "kn": "ತರಕಾರಿ",
        "te": "కూరగాయ",
        "hi": "सब्ज़ी",
    },
    "Nut / Dry Fruit": {
        "en": "Nut / Dry Fruit",
        "kn": "ಬೀಜ / ಒಣ ಹಣ್ಣು",
        "te": "గింజ / డ్రై ఫ్రూట్",
        "hi": "मेवा / सूखा फल",
    },
    "Plant / Crop": {
        "en": "Plant / Crop",
        "kn": "ಸಸ್ಯ / ಬೆಳೆ",
        "te": "మొక్క / పంట",
        "hi": "पौधा / फसल",
    },
}


def translate_plant_name(common_name, lang="en", scientific_name=""):
    """
    Translate a plant/fruit/vegetable/nut common name into English, Kannada, Telugu, or Hindi.
    Scientific names are never translated and are used as secondary lookup keys.
    """
    if not common_name and not scientific_name:
        return ""

    target_lang = lang if lang in ("en", "kn", "te", "hi") else "en"
    raw = (common_name or "").strip()

    if raw in PLANT_NAME_TRANSLATIONS:
        return PLANT_NAME_TRANSLATIONS[raw].get(target_lang, raw)

    low = raw.lower()
    for key, mapping in PLANT_NAME_TRANSLATIONS.items():
        if key.lower() == low:
            return mapping.get(target_lang, raw)

    sci_low = (scientific_name or "").strip().lower()
    if sci_low:
        for sci_prefix, canonical in SCIENTIFIC_TO_COMMON_KEY.items():
            if sci_prefix in sci_low and canonical in PLANT_NAME_TRANSLATIONS:
                return PLANT_NAME_TRANSLATIONS[canonical].get(target_lang, raw)

    return raw or scientific_name


def infer_plant_category(common_name, scientific_name=""):
    """Infer category for PlantNet matches."""
    nuts = {"almond", "almonds", "cashew", "walnut", "hazelnut", "chestnut", "pistachio"}
    fruits = {
        "apple", "banana", "mango", "grapes", "grape", "orange", "pineapple",
        "pomegranate", "watermelon", "lemon", "lime", "pear", "kiwi",
        "strawberry", "papaya", "guava", "jackfruit", "peach", "cherry",
        "avocado", "blueberry", "plum", "dates", "fig", "lychee", "raspberry",
    }
    vegetables = {
        "tomato", "potato", "sweet potato", "onion", "carrot", "cabbage",
        "wild cabbage", "kale", "broccoli", "cauliflower", "cucumber",
        "eggplant", "brinjal", "bell pepper", "capsicum", "chilli pepper",
        "chilli", "garlic", "ginger", "spinach", "beetroot", "radish",
        "turnip", "okra", "pumpkin", "lettuce", "coriander", "mint", "squash",
    }
    crops = {
        "maize", "corn", "rice", "paddy", "wheat", "barley", "soybean",
        "sugarcane", "cotton", "turmeric", "pigeon pea", "finger millet",
        "peas", "groundnut", "peanut", "mustard", "sunflower", "chickpea",
        "green gram", "black gram", "tobacco", "tea", "coffee", "coconut",
    }
    low = (common_name or "").strip().lower()
    if low in nuts:
        return "Nut / Dry Fruit"
    if low in fruits:
        return "Fruit"
    if low in vegetables:
        return "Vegetable"
    if low in crops:
        return "Agricultural Crop"
    sci_low = (scientific_name or "").lower()
    for sci_prefix, canonical in SCIENTIFIC_TO_COMMON_KEY.items():
        if sci_prefix in sci_low:
            cl = canonical.lower()
            if cl in nuts:
                return "Nut / Dry Fruit"
            if cl in fruits:
                return "Fruit"
            if cl in vegetables:
                return "Vegetable"
            if cl in crops:
                return "Agricultural Crop"
    return "Plant / Crop"


def translate_category(category, lang="en"):
    target_lang = lang if lang in ("en", "kn", "te", "hi") else "en"
    return CATEGORY_TRANSLATIONS.get(category, {}).get(target_lang, category)
