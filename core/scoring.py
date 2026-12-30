TARGET_BUSINESS_TYPE = {'gym','ecommerce','education','coaching','local_service'}

def cal_score(lead):
    score = 0 

    type = (lead.get("business_type")or"").strip().lower()
    if type in TARGET_BUSINESS_TYPE:
        score+=30

    if (lead.get('contact') or "").strip():
        score+=20

    if (lead.get('website') or "").strip():
        score+=15

    if (lead.get('city') or "").strip():
        score+=10

    return score
