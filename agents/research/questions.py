COMMON = {
    "offer": "What products or services does this business offer?",
    "enquiry": "Can customers enquire, book or reserve online?",
    "reviews": "Are customer reviews or testimonials shown?",
    "promotion": "Are any offers, events or packages promoted?",
}

BY_TYPE = {
    "restaurant": {"ordering": "Can customers order food online or get delivery?"},
    "gym": {"membership": "Are membership plans, prices or a free trial shown?"},
}


def get_questions(business_type):
    return {**COMMON, **BY_TYPE.get(business_type, {})}