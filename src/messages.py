"""Message templates. Two languages, same facts, no invented claims."""

T = {
    "ask_service": {
        "en": "Hi {name}, thanks for writing. What do you need first: an online catalog, a quote desk, or automation for your team?",
        "hi": "Namaste {name}, message ke liye shukriya. Sabse pehle kya chahiye: online catalog, quote desk, ya team ke liye automation?",
    },
    "ask_budget": {
        "en": "Thanks. What budget range are you working with: under 10k, 10k to 25k, 25k to 50k, or above 50k?",
        "hi": "Dhanyavaad. Budget range kya hai: 10k se kam, 10k-25k, 25k-50k, ya 50k se zyada?",
    },
    "ask_timeline": {
        "en": "And when would you want it live: now, this month, or later?",
        "hi": "Aur kab tak live chahiye: abhi, is mahine, ya baad me?",
    },
    "offer_slots": {
        "en": "I can hold one of these for a 20 minute call: {slots}. Reply with the one you want.",
        "hi": "In me se koi ek slot 20 minute call ke liye hold kar sakta hoon: {slots}. Jo chahiye woh reply karein.",
    },
    "booked": {
        "en": "Booked: {slot}. I will send a reminder a day before. Reply here if you need to move it.",
        "hi": "Book ho gaya: {slot}. Ek din pehle reminder bhej dunga. Badalna ho to yahin reply karein.",
    },
    "reminder": {
        "en": "Reminder: our call is tomorrow, {slot}. Anything you want me to look at first?",
        "hi": "Reminder: kal {slot} par call hai. Pehle se kuch dekhna hai to batayein.",
    },
    "nurture": {
        "en": "Understood. I will send the pricing guide and check back in a few days. No pressure.",
        "hi": "Samajh gaya. Pricing guide bhej deta hoon aur kuch din me phir poochh loonga. Koi pressure nahi.",
    },
    "followup": {
        "en": "Checking in as promised: still want the catalog this month?",
        "hi": "Jaise kaha tha, check kar raha hoon: is mahine catalog chahiye?",
    },
    "escalate_lead": {
        "en": "Thanks, I am passing this to the studio owner who will reply here shortly.",
        "hi": "Dhanyavaad, main yeh studio owner ko de raha hoon, woh yahin reply karenge.",
    },
    "decline": {
        "en": "That is outside what we build, so I will not waste your time. Happy to point you elsewhere.",
        "hi": "Yeh hamare kaam se bahar hai, isliye aapka time nahi lena chahta. Kahin aur bhej sakta hoon.",
    },
}


def t(key, language="en", **kw):
    lang = "hi" if str(language).lower().startswith("hi") else "en"
    return T[key][lang].format(**kw)
