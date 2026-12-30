from database.db import pool
from core.scoring import cal_score

SAMPLE_LEADS = [
    {
        "company_name": "SmileCare Dental Clinic",
        "website": "https://smilecaredental.example",
        "business_type": "clinic",
        "city": "Pune",
        "contact": "contact@smilecaredental.example",
    },
    {
        "company_name": "BrightPath JEE Coaching",
        "website": "https://brightpath.example",
        "business_type": "coaching",
        "city": "Jaipur",
        "contact": "+91-9000000001",
    },
    {
        "company_name": "UrbanThreads Ethnic Wear",
        "website": "https://urbanthreads.example",
        "business_type": "ecommerce",
        "city": "Surat",
        "contact": "hello@urbanthreads.example",
    },
    {
        "company_name": "QuickFix AC Services",
        "website": "",
        "business_type": "local_service",
        "city": "Nagpur",
        "contact": "+91-9000000002",
    },
    {
        "company_name": "GreenLeaf Yoga Studio",
        "website": "https://greenleafyoga.example",
        "business_type": "local_service",
        "city": "Bengaluru",
        "contact": "",
    },
    {
        "company_name": "Apex Manufacturing Co",
        "website": "https://apexmfg.example",
        "business_type": "b2b",
        "city": "Indore",
        "contact": "info@apexmfg.example",
    },
    {
        "company_name": "Lotus Skin & Hair Clinic",
        "website": "https://lotusskin.example",
        "business_type": "clinic",
        "city": "Mumbai",
        "contact": "+91-9000000003",
    },
    {
        "company_name": "SkillSpark Online Academy",
        "website": "https://skillspark.example",
        "business_type": "education",
        "city": "Hyderabad",
        "contact": "team@skillspark.example",
    },
    {
        "company_name": "Shree Ganesh Hardware",
        "website": "",
        "business_type": "retail",
        "city": "Jaipur",
        "contact": "",
    },
    {
        "company_name": "FreshBite Home Bakery",
        "website": "",
        "business_type": "ecommerce",
        "city": "Ahmedabad",
        "contact": "+91-9000000004",
    },
]



def seed_leads():
    inserted = 0 

    with pool.connection() as p:
        for lead in SAMPLE_LEADS:
            exists = p.execute("select 1 from leads where company_name =%s",(lead['company_name'],)).fetchone()
            if exists:
                continue

            score = cal_score(lead)

            p.execute("INSERT INTO leads (company_name,website, business_type, city, contact, status, rule_score) VALUES(%s, %s, %s, %s, %s, 'new', %s)",(lead['company_name'],lead['website'] or "None", lead['business_type'],lead["city"], lead["contact"] or None,score,),) 

            inserted+=1

        print(f"inserted {inserted} new leads\n")

        rows = p.execute("select id,company_name,website,business_type,city,rule_score,status from leads order by rule_score DESC, id ASC").fetchall()

        print("Ranked leads in DB:")
        for r in rows:
            print(
                f"#{r['id']} | score={r['rule_score']} | "
                f"{r['company_name']} | ({r['business_type']}, {r['city']}) | [{r['status']}]"
            )


if __name__ == "__main__":
    seed_leads()

