"""
services/intent_service.py — Intent Classification
Handles Romanized Hindi, Devanagari Hindi, and Marathi (both scripts)
"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

from config import MODEL_PATH

_model_path  = Path(MODEL_PATH).resolve()
_tokenizer   = None
_model       = None
_label_list  = None
_model_ready = False

if _model_path.exists():
    try:
        from transformers import BertTokenizer, BertForSequenceClassification
        import torch
        logger.info(f"Loading intent model from: {_model_path}")
        _tokenizer = BertTokenizer.from_pretrained(str(_model_path))
        _model     = BertForSequenceClassification.from_pretrained(str(_model_path))
        _model.eval()
        if hasattr(_model.config, "id2label"):
            _label_list = [_model.config.id2label[i] for i in range(len(_model.config.id2label))]
            if _label_list and _label_list[0].startswith("LABEL_"):
                logger.warning("⚠️  LABEL_X still in model — run fix_model_labels.py. Using keyword fallback.")
                _model_ready = False
            else:
                _model_ready = True
                logger.info(f"✅ Model ready. {len(_label_list)} intents.")
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
else:
    logger.warning(f"Model not found at {_model_path} — keyword fallback only.")


# ── Keyword map — Romanized + Devanagari + Marathi for all 18 intents ─────────
_KEYWORD_MAP = {

    "check_installment_status": [
        # Romanized Hindi
        "kist", "kist kab", "kab aayegi", "kab aayega", "kist check",
        "installment", "installment status", "check installment",
        "pm kisan payment", "pm kisan paise", "2000", "6000",
        "payment status", "transaction", "15th installment", "14th installment",
        "pichli kist", "kist release", "payment reflect",
        # Devanagari Hindi
        "किस्त", "किस्त कब", "कब आएगी", "कब आयेगी", "किस्त आई",
        "किस्त की स्थिति", "पैसे आए", "पैसे कब", "भुगतान",
        "पीएम किसान किस्त", "पी एम किसान किस्त",
        "ट्रांजेक्शन", "पेमेंट स्टेटस", "खाते में", "रिफ्लेक्ट",
        # Marathi
        "हप्ता", "हप्ता कधी", "हप्ता तपासा", "पैसे कधी", "हप्त्याची स्थिती",
        "ट्रान्सफर स्टेटस", "हप्ता क्रेडिट", "मागचा हप्ता", "transaction pending",
        "transfer hua", "reflect nahi", "account me reflect", "paisa transfer",
        "ट्रांसफर हुआ", "रिफ्लेक्ट नहीं", "खाते में नहीं",
    ],

    "register_pmkisan": [
        # Romanized
        "register", "registration", "pm kisan register", "kisan registration",
        "new farmer", "pm kisan signup", "pm kisan me register",
        "naam jodna", "enrollment", "csc register", "first-time registration",
        # Devanagari Hindi
        "पंजीकरण", "नया पंजीकरण", "पंजीकरण करना", "किसान पंजीकरण",
        "पीएम किसान पंजीकरण", "नया किसान", "पंजीकृत", "नाम जोड़ना",
        # Marathi
        "नोंदणी", "नवीन नोंदणी", "शेतकरी नोंदणी", "पीएम किसान नोंदणी",
        "पहिल्यांदा नोंदणी", "स्वतः नोंदणी",
    ],

    "beneficiary_list_pmkisan": [
        # Romanized
        "beneficiary list", "beneficiary", "pm kisan list", "village list",
        "gaon ki list", "who got pm kisan", "naam yadi", "approved farmers",
        "district wise list", "suchi",
        # Devanagari Hindi
        "लाभार्थी सूची", "लाभार्थी", "सूची", "गांव की सूची",
        "पीएम किसान सूची", "किसे मिला", "नाम जाँचें", "अनुमोदित किसान",
        # Marathi
        "लाभार्थी यादी", "यादी", "गावाची यादी", "पीएम किसान यादी",
        "नाव यादीत", "मंजूर शेतकरी",
    ],

    "eligibility_pmkisan": [
        # Romanized
        "pm kisan eligible", "pm kisan eligibility", "pm kisan patrata",
        "who can apply pm kisan", "pm kisan criteria", "pm kisan ke liye kaun",
        "landholding limit", "sarkari karmchari", "family income criteria",
        # Devanagari Hindi
        "पात्रता", "पीएम किसान पात्रता", "कौन आवेदन", "कौन पात्र",
        "योग्यता", "पीएम किसान के लिए कौन", "भूमि सीमा", "सरकारी कर्मचारी",
        # Marathi
        "पात्रता", "पीएम किसान पात्रता", "कोण अर्ज", "पीएम किसान निकष",
        "जमीन मर्यादा", "अल्पभूधर शेतकरी",
    ],

    "documents_pmkisan": [
        # Romanized
        "documents pm kisan", "pm kisan documents", "pm kisan kagaz",
        "pm kisan papers", "documents required pm kisan",
        "aadhaar ke bina", "praman patra", "zameen ke kagaz",
        "bank account details", "land ownership proof",
        # Devanagari Hindi
        "दस्तावेज़", "पीएम किसान दस्तावेज़", "कागज़ात", "आवश्यक दस्तावेज़",
        "पीएम किसान के लिए दस्तावेज़", "प्रमाण पत्र", "ज़मीन के कागज़",
        # Marathi
        "कागदपत्रे", "पीएम किसान कागदपत्रे", "आवश्यक कागदपत्रे",
        "जमिनीचे कागद", "मालकी हक्क",
        # Generic doc keywords (garble-resistant)
        "passbook", "पासबुक", "बँक पासबुक", "bank passbook",
        "upload", "अपलोड", "अप्लोड",
        "copy", "कोपी", "प्रत", "कागद", "कागदाची",
    ],

    "update_aadhaar_pmkisan": [
        # Romanized
        "aadhaar update", "aadhar update", "pm kisan aadhar",
        "aadhaar link pm kisan", "aadhar correction",
        "naam aadhar mismatch", "csc se aadhar", "aadhaar link na hone",
        # Devanagari Hindi
        "आधार", "आधार अपडेट", "आधार सुधार", "आधार लिंक",
        "पीएम किसान आधार", "आधार जोड़ना", "नाम आधार मिसमैच",
        # Marathi
        "आधार", "आधार अपडेट", "आधार जोडणे", "पीएम किसान आधार",
        "आधार ऑनलाइन",
    ],

    "apply_ladki_bahin": [
        # Romanized
        "apply ladki bahin", "ladki bahin apply", "ladki bahin registration",
        "majhi ladki bahin apply", "ladki bahin form", "ladki bahin me apply",
        "ladki bahin aavedan", "naya form", "online registration",
        "application portal", "arji submit", "mobile se apply",
        "form download", "application submit", "registration portal",
        # Devanagari Hindi
        "लाडकी बहन", "लाड़की बहन", "लाडली बहन",
        "माझी लाडकी बहीण", "लाडकी बहन आवेदन", "लाडकी बहन अर्ज",
        "लाडकी बहन के लिए आवेदन", "लाडकी बहन योजना",
        "नया फॉर्म", "ऑनलाइन रजिस्ट्रेशन", "आवेदन पोर्टल",
        # Marathi
        "लाडकी बहीण", "लाडकी बहीण अर्ज", "माझी लाडकी बहीण",
        "लाडकी बहीण योजना", "लाडकी बहीण नोंदणी",
        "नवीन फॉर्म", "अर्ज सबमिट", "नोंदणी पोर्टल",
        "फॉर्म डाउनलोड", "nari shakti", "nari.maharashtra",
    ],

    "eligibility_ladki_bahin": [
        # Romanized
        "ladki bahin eligible", "ladki bahin eligibility",
        "who can apply ladki bahin", "ladki bahin criteria",
        "mahila eligible", "age criteria", "income seema",
        "gaon me rehne wali mahila", "kaun eligible",
        # Devanagari Hindi
        "लाडकी बहन पात्रता", "लाडकी बहन के लिए कौन",
        "लाडकी बहन योग्यता", "महिला पात्र", "आयु सीमा", "आय सीमा",
        "ग्रामीण महिला", "कौन पात्र",
        # Marathi
        "लाडकी बहीण पात्रता", "लाडकी बहीण निकष",
        "लाडकी बहीण कोण पात्र", "महिला पात्रता",
        "वय मर्यादा", "उत्पन्न मर्यादा", "ग्रामीण महिला",
        "mahilaye", "mahila patra", "sirf mahila", "patra hain",
        "महिलाये", "पात्र हैं", "महिला पात्र",
    ],

    "documents_ladki_bahin": [
        # Romanized
        "ladki bahin documents", "ladki bahin kagaz",
        "documents required ladki bahin", "ladki bahin papers",
        "address proof", "aadhaar card dena", "income certificate",
        "bank passbook copy", "kaunse documents",
        # Devanagari Hindi
        "लाडकी बहन दस्तावेज़", "लाडकी बहन कागज़",
        "लाडकी बहन के लिए दस्तावेज़", "आय प्रमाण पत्र",
        # Marathi
        "लाडकी बहीण कागदपत्रे", "लाडकी बहीण दस्तावेज",
        "उत्पन्नाचा दाखला", "रहिवास पुरावा",
        # Generic doc keywords (garble-resistant)
        "passbook", "पासबुक", "बँक पासबुक", "bank passbook",
        "upload", "अपलोड", "अप्लोड",
        "copy", "कोपी", "प्रत", "कागद", "कागदाची",
    ],

    "status_ladki_bahin": [
        # Romanized
        "ladki bahin status", "ladki bahin application status",
        "ladki bahin check", "ladki bahin approved",
        "form ka status", "application approve", "arji process",
        "payment release", "approval status",
        # Devanagari Hindi
        "लाडकी बहन स्थिति", "लाडकी बहन आवेदन स्थिति",
        "लाडकी बहन चेक", "फॉर्म स्टेटस", "आवेदन स्वीकृत",
        "पेमेंट रिलीज़",
        # Marathi
        "लाडकी बहीण स्थिती", "लाडकी बहीण अर्ज स्थिती",
        "अर्ज मंजूर", "अप्रूवल स्टेटस", "अर्ज pending",
        "payment process",
        "arji process", "abhi process", "process me hai",
        "अर्जी प्रोसेस", "प्रोसेस में",
    ],

    "benefits_ladki_bahin": [
        # Romanized
        "1500", "ladki bahin benefit", "ladki bahin paise",
        "ladki bahin amount", "ladki bahin kitna paisa",
        "rashi", "financial support", "kul labh", "har mahine paisa",
        "seedha bank", "dbt", "mahila ko kya milta",
        "labh kab milna", "rashi prativarsha",
        # Devanagari Hindi
        "लाडकी बहन लाभ", "1500 रुपये", "लाडकी बहन पैसे",
        "लाडकी बहन राशि", "प्रति माह 1500",
        "वित्तीय सहायता", "कुल लाभ", "हर महीने पैसे",
        "सीधे बैंक", "डीबीटी",
        # Marathi
        "लाडकी बहीण फायदे", "1500 रुपये", "लाडकी बहीण पैसे",
        "दरमहा 1500", "आर्थिक मदत", "एकूण लाभ",
        "थेट बँकेत", "रक्कम", "लाभाची माहिती",
        "paisa har mahine", "har mahine paisa", "mahine milta",
        "प्रति माह पैसे", "हर महीने",
    ],

    "last_date_ladki_bahin": [
        # Romanized
        "last date ladki bahin", "ladki bahin deadline",
        "ladki bahin last date", "antim tithi", "deadline extend",
        "kab tak form", "last date ke baad", "registration band",
        "shevatchi tarik", "apply karnyachi deadline",
        "window band", "registration open",
        # Devanagari Hindi
        "अंतिम तारीख लाडकी", "लाडकी बहन अंतिम तिथि",
        "आवेदन की अंतिम तिथि", "अंतिम तिथि", "डेडलाइन",
        "कब तक फॉर्म", "आखिरी तारीख", "इस श्कीम की लास्ट",
        "scheme ki last date", "last date kya hai",
        # Marathi
        "शेवटची तारीख", "लाडकी बहीण अंतिम तारीख",
        "अर्जाची अंतिम तारीख", "नोंदणी किती दिवस",
        "अर्ज deadline", "शेवटची नोंदणी",
    ],

    "apply_subsidy_mahadbt": [
        # Romanized
        "mahadbt apply", "mahadbt subsidy", "subsidy apply",
        "mahadbt me apply", "mahadbt anudan",
        "sarkari sahay", "online form", "nayi scheme arji",
        "shetkari grant", "kisan yojana registration",
        # Devanagari Hindi
        "महाडीबीटी", "महाडीबीटी आवेदन", "अनुदान", "सब्सिडी",
        "महाडीबीटी अनुदान", "कृषि अनुदान", "सरकारी सहायता",
        # Marathi
        "महाडीबीटी", "महाडीबीटी अर्ज", "अनुदान", "शेती अनुदान",
        "महाडीबीटी अनुदान अर्ज", "शेतकरी अनुदान",
    ],

    "subsidy_status_mahadbt": [
        # Romanized
        "mahadbt status", "subsidy status", "mahadbt application status",
        "mahadbt check", "form verify", "application ka status",
        "grant sanction", "arji approve",
        # Devanagari Hindi
        "महाडीबीटी स्थिति", "अनुदान स्थिति", "महाडीबीटी आवेदन स्थिति",
        "फॉर्म वेरीफाई", "आवेदन का स्टेटस",
        # Marathi
        "महाडीबीटी स्थिती", "अनुदान स्थिती",
        "अर्ज मंजूर", "grant sanction", "अर्ज approve",
        "payment release zala",
    ],

    "eligibility_mahadbt": [
        # Romanized
        "mahadbt eligible", "mahadbt eligibility", "mahadbt criteria",
        "who can apply mahadbt", "small farmer", "women farmers eligible",
        "land holding limit",
        # Devanagari Hindi
        "महाडीबीटी पात्रता", "महाडीबीटी के लिए कौन",
        "छोटे किसान", "महिला किसान पात्र",
        # Marathi
        "महाडीबीटी पात्रता", "महाडीबीटी निकष",
        "अल्पभूधर शेतकरी", "महिला शेतकरी पात्र",
    ],

    "documents_mahadbt": [
        # Romanized
        "mahadbt documents", "mahadbt kagaz", "documents mahadbt",
        "documents required mahadbt", "zameen ka record",
        "aadhaar aur bank details", "income certificate mahadbt",
        # Devanagari Hindi
        "महाडीबीटी दस्तावेज़", "महाडीबीटी कागज़",
        "आय प्रमाण पत्र महाडीबीटी", "ज़मीन का रिकॉर्ड",
        # Marathi
        "महाडीबीटी कागदपत्रे", "जमिनीचा उतारा",
        # Generic doc keywords (garble-resistant)
        "passbook", "पासबुक", "बँक पासबुक", "bank passbook",
        "upload", "अपलोड", "अप्लोड",
        "copy", "कोपी", "प्रत", "कागद", "कागदाची",
    ],

    "scheme_information_mahadbt": [
        # Romanized
        "about mahadbt", "what is mahadbt", "mahadbt schemes",
        "mahadbt portal", "mahadbt kya hai",
        "pashupalan sahay", "drip irrigation", "agriculture equipment",
        "navin yojana", "shetkaryansathi yojana",
        # Devanagari Hindi
        "महाडीबीटी क्या है", "महाडीबीटी के बारे में",
        "महाडीबीटी योजनाएं", "पशुपालन", "ड्रिप सिंचाई",
        # Marathi
        "महाडीबीटी काय आहे", "महाडीबीटी माहिती",
        "महाडीबीटी योजना", "ठिबक सिंचन", "कृषी अवजारे",
    ],

    "login_help_mahadbt": [
        # Romanized
        "mahadbt login", "mahadbt password", "forgot password mahadbt",
        "login help mahadbt", "mahadbt otp",
        "login nahi ho raha", "account block", "otp nahi aa raha",
        "password reset", "portal error", "user id", "account lock",
        # Devanagari Hindi
        "लॉगिन", "पासवर्ड", "महाडीबीटी लॉगिन", "पासवर्ड भूल गया",
        "लॉगिन नहीं हो रहा", "अकाउंट ब्लॉक", "ओटीपी नहीं आ रहा",
        "पोर्टल एरर",
        # Marathi
        "लॉगिन", "पासवर्ड", "महाडीबीटी लॉगिन", "पासवर्ड विसरलो",
        "account lock", "OTP येत नाही", "login error",
        "user ID मिळवायचा",
        "otp receive nahi", "otp nahi milta", "receive nahi ho raha", "otp not received",
    ],
}


# Scheme anchors — resolve generic keywords to correct scheme-specific intent
_SCHEME_ANCHORS = {
    "pmkisan":     ["pm kisan", "पीएम किसान", "kisan", "किसान", "pm-kisan",
                    "pm_kisan", "pmkisan"],
    "ladki_bahin": ["ladki bahin", "लाडकी बहीण", "लाडकी बहन", "majhi ladki",
                    "ladki", "लाडकी", "nari shakti", "nari.maharashtra"],
    "mahadbt":     ["mahadbt", "महाडीबीटी", "subsidy", "anudan", "अनुदान",
                    "mahadbt.maharashtra"],
}

# Generic keywords ambiguous across schemes — require anchor to resolve
_GENERIC_DOC_KEYWORDS = {
    "passbook", "पासबुक", "upload", "अपलोड", "अप्लोड",
    "copy", "कोपी", "प्रत", "कागद", "कागदाची",
    "bank passbook", "बँक पासबुक",
}

def _detect_scheme_anchor(text_lower: str) -> str | None:
    for scheme, anchors in _SCHEME_ANCHORS.items():
        if any(a.lower() in text_lower for a in anchors):
            return scheme
    return None


def _keyword_classify(text: str) -> dict:
    text_lower = text.lower()
    scores = {}
    for intent, keywords in _KEYWORD_MAP.items():
        score = sum(
            3 if len(kw) > 10 else 2 if len(kw) > 5 else 1
            for kw in keywords if kw.lower() in text_lower
        )
        if score > 0:
            scores[intent] = score

    if not scores:
        return {"intent": "unknown", "confidence": 0.0, "method": "keyword"}

    best_intent = max(scores, key=scores.get)
    best_score  = scores[best_intent]

    # If top match is a documents_* intent driven only by generic keywords,
    # verify with scheme anchor to avoid cross-scheme confusion
    if best_intent.startswith("documents_"):
        matched_kws = [kw for kw in _KEYWORD_MAP[best_intent]
                       if kw.lower() in text_lower]
        all_generic = all(kw.lower() in _GENERIC_DOC_KEYWORDS
                          for kw in matched_kws)
        if all_generic:
            anchor = _detect_scheme_anchor(text_lower)
            if anchor == "pmkisan":
                best_intent = "documents_pmkisan"
            elif anchor == "ladki_bahin":
                best_intent = "documents_ladki_bahin"
            elif anchor == "mahadbt":
                best_intent = "documents_mahadbt"
            else:
                logger.info("Generic doc keywords with no scheme anchor — unknown")
                return {"intent": "unknown", "confidence": 0.0, "method": "keyword"}

    confidence = min(0.45 + best_score * 0.07, 0.88)
    top3 = sorted(scores.items(), key=lambda x: -x[1])[:3]
    logger.info(f"Keyword top-3: {top3}")
    return {"intent": best_intent, "confidence": confidence, "method": "keyword"}


def classify_intent(text: str, language: str = "en") -> dict:
    if not text or not text.strip():
        return {"intent": "unknown", "confidence": 0.0, "method": "keyword"}

    logger.info(f"classify_intent: lang={language} text='{text[:80]}'")

    # ── Keyword-first for Hindi / Marathi ────────────────────────────────────
    # Faster-Whisper outputs Devanagari for hi/mr, but mBERT was trained on
    # Romanized text — keyword bridge fixes script mismatch without touching
    # the trained model or the paper's reported accuracy.
    if language in ("hi", "mr"):
        kw_result = _keyword_classify(text)
        if kw_result["intent"] != "unknown":
            logger.info(f"Keyword-first (lang={language}) → {kw_result['intent']}")
            return kw_result
        logger.info(f"Keyword-first found nothing (lang={language}) — falling through to mBERT")
    # ─────────────────────────────────────────────────────────────────────────

    if _model_ready and _tokenizer and _model and _label_list:
        try:
            import torch
            inputs = _tokenizer(text, return_tensors="pt", truncation=True,
                                padding=True, max_length=128)
            with torch.no_grad():
                outputs = _model(**inputs)

            probs      = torch.softmax(outputs.logits, dim=1)[0]
            top_idx    = int(probs.argmax())
            confidence = float(probs[top_idx])
            top5 = [(_label_list[i], round(float(probs[i]), 3))
                    for i in probs.topk(5).indices.tolist()]
            logger.info(f"Model top-5: {top5}")

            if confidence >= 0.45:
                intent = _label_list[top_idx]
                logger.info(f"Model → {intent} ({confidence:.3f})")
                return {"intent": intent, "confidence": confidence, "method": "model"}
            else:
                logger.info(f"Model confidence {confidence:.3f} too low — keyword fallback")

        except Exception as e:
            logger.error(f"Model error: {e}")

    return _keyword_classify(text)
