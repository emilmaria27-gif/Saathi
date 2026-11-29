"""Spoken and on-screen strings. Hindi and Malayalam need native-speaker review before launch."""


def inr(n: int) -> str:
    """Indian digit grouping: 120000 -> 1,20,000."""
    s, neg = str(abs(int(n))), n < 0
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if neg else "") + s


T = {
    "en": {
        "greet": "Namaskaram. Say a credit or a payment. Example: Ramesh 500 rupees credit.",
        "confirm_credit": "{name}, {amt} rupees, credit. Correct?",
        "confirm_payment": "{name} paid {amt} rupees. Correct?",
        "confirm_sale": "Cash sale, {amt} rupees. Correct?",
        "confirm_large": "Large amount: {amt} rupees. Really save?",
        "done_owes": "Done. {name} owes {bal}.",
        "done_clear": "Done. {name} has no dues.",
        "done_sale": "Done. Cash sale {amt} saved.",
        "ask_type": "Credit or paid?",
        "ask_amount": "How much?",
        "ask_amount_choice": "Which amount?",
        "ask_which": "Which {name}?",
        "ask_new": "New customer {name}. Add?",
        "ask_name": "Which customer?",
        "ask_correct": "Which part is wrong: name, amount or type?",
        "ask_value_amount": "Say the amount.",
        "ask_value_name": "Say the name.",
        "balance_owes": "{name} owes {bal}.",
        "balance_clear": "{name} has no dues.",
        "unknown_customer": "I do not know {name}. Say a credit to add them.",
        "dues_list": "Top dues: {items}.",
        "dues_none": "No dues. All clear.",
        "summary": "Today: sales {sales}, new credit {credit}, collected {collected}. Top dues: {items}.",
        "summary_nodues": "Today: sales {sales}, new credit {credit}, collected {collected}. No dues.",
        "undo_done": "Removed: {desc}.",
        "undo_none": "Nothing to undo.",
        "cancelled": "Okay, cancelled.",
        "not_understood": "I did not understand. Try: Ramesh 500 credit.",
        "fail2": "Still unclear. Type it in the box below.",
        "yesno": "Please say yes or no.",
        "tone": "Gentle or firm?",
        "reminder_ready": "Reminder for {name} is ready. Tap Send on WhatsApp.",
        "b_yes": "Yes", "b_no": "No", "b_credit": "Credit", "b_paid": "Paid",
        "b_name": "Name", "b_amount": "Amount", "b_type": "Type",
        "b_gentle": "Gentle", "b_firm": "Firm",
        "rem_gentle": "Namaste {name}, a gentle reminder from {shop}: Rs {amt} is pending. "
                      "UPI: {upi}. Reply STOP to opt out.",
        "rem_firm": "Hello {name}, Rs {amt} is overdue at {shop}. Please pay today. "
                    "UPI: {upi}. Reply STOP to opt out.",
    },
    "hi": {
        "greet": "नमस्ते। उधार या जमा बोलिए। जैसे: रमेश 500 रुपये उधार।",
        "confirm_credit": "{name}, {amt} रुपये, उधार। सही है?",
        "confirm_payment": "{name} ने {amt} रुपये दिए। सही है?",
        "confirm_sale": "नकद बिक्री, {amt} रुपये। सही है?",
        "confirm_large": "बड़ी रकम: {amt} रुपये। पक्का सेव करूँ?",
        "done_owes": "हो गया। {name} का बकाया {bal}।",
        "done_clear": "हो गया। {name} का कोई बकाया नहीं।",
        "done_sale": "हो गया। नकद बिक्री {amt} सेव।",
        "ask_type": "उधार या जमा?",
        "ask_amount": "कितना?",
        "ask_amount_choice": "कौन सी रकम?",
        "ask_which": "कौन सा {name}?",
        "ask_new": "नया ग्राहक {name}। जोड़ दूँ?",
        "ask_name": "किसका?",
        "ask_correct": "क्या गलत है: नाम, रकम या प्रकार?",
        "ask_value_amount": "रकम बोलिए।",
        "ask_value_name": "नाम बोलिए।",
        "balance_owes": "{name} का बकाया {bal}।",
        "balance_clear": "{name} का कोई बकाया नहीं।",
        "unknown_customer": "{name} को नहीं जानता। उधार बोलिए, जोड़ दूँगा।",
        "dues_list": "सबसे ज़्यादा बकाया: {items}।",
        "dues_none": "कोई बकाया नहीं।",
        "summary": "आज: बिक्री {sales}, नया उधार {credit}, वसूली {collected}। बकाया: {items}।",
        "summary_nodues": "आज: बिक्री {sales}, नया उधार {credit}, वसूली {collected}। कोई बकाया नहीं।",
        "undo_done": "हटाया: {desc}।",
        "undo_none": "हटाने के लिए कुछ नहीं।",
        "cancelled": "ठीक है, रद्द।",
        "not_understood": "समझ नहीं आया। बोलिए: रमेश 500 उधार।",
        "fail2": "अभी भी साफ़ नहीं। नीचे बॉक्स में लिखिए।",
        "yesno": "हाँ या नहीं बोलिए।",
        "tone": "नरम या सख़्त?",
        "reminder_ready": "{name} के लिए रिमाइंडर तैयार है। WhatsApp पर भेजें दबाइए।",
        "b_yes": "हाँ", "b_no": "नहीं", "b_credit": "उधार", "b_paid": "जमा",
        "b_name": "नाम", "b_amount": "रकम", "b_type": "प्रकार",
        "b_gentle": "नरम", "b_firm": "सख़्त",
        "rem_gentle": "नमस्ते {name}, {shop} की ओर से याद दिलाना: Rs {amt} बाकी है। "
                      "UPI: {upi}। बंद करने के लिए STOP लिखें।",
        "rem_firm": "नमस्ते {name}, {shop} का Rs {amt} बकाया है। कृपया आज दें। "
                    "UPI: {upi}। बंद करने के लिए STOP लिखें।",
    },
    "ml": {
        "greet": "നമസ്കാരം. കടം അല്ലെങ്കിൽ പണം കിട്ടിയത് പറയൂ. ഉദാ: രമേഷ് 500 രൂപ കടം.",
        "confirm_credit": "{name}, {amt} രൂപ, കടം. ശരിയാണോ?",
        "confirm_payment": "{name} {amt} രൂപ തന്നു. ശരിയാണോ?",
        "confirm_sale": "ക്യാഷ് വിൽപ്പന, {amt} രൂപ. ശരിയാണോ?",
        "confirm_large": "വലിയ തുക: {amt} രൂപ. സേവ് ചെയ്യട്ടെ?",
        "done_owes": "ചെയ്തു. {name} തരാനുള്ളത് {bal} രൂപ.",
        "done_clear": "ചെയ്തു. {name} ഇനി തരാനില്ല.",
        "done_sale": "ചെയ്തു. ക്യാഷ് വിൽപ്പന {amt} രൂപ.",
        "ask_type": "കടമാണോ, പണം തന്നതാണോ?",
        "ask_amount": "എത്ര രൂപ?",
        "ask_amount_choice": "ഏത് തുക?",
        "ask_which": "ഏത് {name}?",
        "ask_new": "പുതിയ ആൾ {name}. ചേർക്കട്ടെ?",
        "ask_name": "ആരാണ്?",
        "ask_correct": "ഏതാണ് തെറ്റ്: പേര്, തുക, അതോ തരം?",
        "ask_value_amount": "തുക പറയൂ.",
        "ask_value_name": "പേര് പറയൂ.",
        "balance_owes": "{name} തരാനുള്ളത് {bal} രൂപ.",
        "balance_clear": "{name} ഇനി തരാനില്ല.",
        "unknown_customer": "{name} എന്ന ആളെ അറിയില്ല. കടം പറഞ്ഞാൽ ചേർക്കാം.",
        "dues_list": "ബാക്കി: {items}.",
        "dues_none": "ആരും തരാനില്ല.",
        "summary": "ഇന്ന്: വിൽപ്പന {sales}, പുതിയ കടം {credit}, കിട്ടിയത് {collected}. ബാക്കി: {items}.",
        "summary_nodues": "ഇന്ന്: വിൽപ്പന {sales}, പുതിയ കടം {credit}, കിട്ടിയത് {collected}. ബാക്കി ആരുമില്ല.",
        "undo_done": "ഒഴിവാക്കി: {desc}.",
        "undo_none": "ഒഴിവാക്കാൻ ഒന്നുമില്ല.",
        "cancelled": "ശരി, വേണ്ട.",
        "not_understood": "മനസ്സിലായില്ല. ഉദാ: രമേഷ് 500 കടം.",
        "fail2": "ഇപ്പോഴും വ്യക്തമല്ല. താഴെ ബോക്സിൽ ടൈപ്പ് ചെയ്യൂ.",
        "yesno": "അതെ അല്ലെങ്കിൽ അല്ല എന്ന് പറയൂ.",
        "tone": "സൗമ്യമായോ കർശനമായോ?",
        "reminder_ready": "{name}ന്റെ ഓർമ്മപ്പെടുത്തൽ തയ്യാർ. വാട്സ്ആപ്പിൽ അയയ്ക്കൂ.",
        "b_yes": "അതെ", "b_no": "അല്ല", "b_credit": "കടം", "b_paid": "പണം",
        "b_name": "പേര്", "b_amount": "തുക", "b_type": "തരം",
        "b_gentle": "സൗമ്യം", "b_firm": "കർശനം",
        "rem_gentle": "നമസ്കാരം {name}, {shop}-ൽ നിന്നുള്ള ഓർമ്മപ്പെടുത്തൽ: Rs {amt} ബാക്കിയുണ്ട്. "
                      "UPI: {upi}. നിർത്താൻ STOP അയയ്ക്കൂ.",
        "rem_firm": "നമസ്കാരം {name}, {shop}-ൽ Rs {amt} കുടിശ്ശികയാണ്. ഇന്ന് തന്നെ നൽകൂ. "
                    "UPI: {upi}. നിർത്താൻ STOP അയയ്ക്കൂ.",
    },
}
LANGS = {"en": "English", "hi": "हिन्दी", "ml": "മലയാളം"}


def t(lang: str, key: str, **kw) -> str:
    table = T.get(lang) or T["en"]
    return (table.get(key) or T["en"][key]).format(**kw)
