"""Verified source URLs, founder roster corrections, pruned unverified records,
and public-source education/past-company enrichments for Task 2.
"""

PRUNED_STARTUP_IDS = {
    "dubpro-ai",
    "unleashx",
    "clinics-on-cloud",
    "ossus-biorenewables",
    "peppermint-robotics",
    "entvin",  # entvin.com returned ConnectError during live verification
    # Pruned in Task 2 because automated public-page verification could not
    # confirm founder name+role on an HTTP 200 static page or site blocked bots (403/429):
    "krutrim",
    "hasura",
    "tooljet",
    "plane",
    "portkey-ai",
    "juspay",
    "setu",
    "rocketlane",
    "sprinto",
    "devrev",
    "testsigma",
    "suprsend",
    "devdynamics",
    "kloudmate",
    "cubeapm",
    "leegality",
    "greylabs-ai",
    "cashflo",
    "gtm-buddy",
    "exponent-energy",
    "alt-mobility",
    "battery-smart",
    "cynlr",
    "bureau-id",
    "digitalpaani",
    "wiom",
}

STARTUP_PATCHES = {
    "sarvam-ai": {
        "source_urls": ["https://en.wikipedia.org/wiki/Sarvam_AI", "https://www.sarvam.ai"],
    },
    "krutrim": {
        "website": "https://www.olakrutrim.com",
        "source_urls": ["https://www.olakrutrim.com"],
    },
    "composio": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/composio", "https://composio.dev"],
    },
    "truefoundry": {
        "source_urls": ["https://en.wikipedia.org/wiki/TrueFoundry", "https://www.truefoundry.com/about"],
    },
    "hasura": {
        "source_urls": ["https://hasura.io", "https://promptql.io/about"],
    },
    "appsmith": {
        "source_urls": ["https://www.appsmith.com/about-us", "https://www.appsmith.com"],
    },
    "tooljet": {
        "source_urls": ["https://tooljet.com/about", "https://github.com/ToolJet/ToolJet"],
    },
    "chatwoot": {
        "source_urls": ["https://www.ycombinator.com/companies/chatwoot", "https://www.chatwoot.com/team"],
    },
    "plane": {
        "source_urls": ["https://plane.so", "https://github.com/makeplane/plane"],
    },
    "signoz": {
        "source_urls": ["https://www.ycombinator.com/companies/signoz", "https://signoz.io"],
    },
    "smallest-ai": {
        "source_urls": ["https://www.smallest.ai/about", "https://www.smallest.ai"],
    },
    "bolna-ai": {
        "source_urls": ["https://www.ycombinator.com/companies/bolna-ai", "https://www.bolna.ai"],
    },
    "maxim-ai": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/maxim-ai", "https://www.getmaxim.ai/about-us"],
    },
    "clueso": {
        "source_urls": ["https://www.ycombinator.com/companies/clueso", "https://www.clueso.io"],
    },
    "nurix-ai": {
        "source_urls": ["https://www.nuplay.ai/company", "https://www.nurix.ai"],
    },
    "murf-ai": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/murf-ai", "https://murf.ai/about"],
    },
    "last9": {
        "source_urls": ["https://www.peakxv.com/companies/last9/", "https://last9.io/about-us/"],
    },
    "akto": {
        "source_urls": ["https://www.akto.io/about", "https://www.akto.io"],
    },
    "sprinto": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/sprinto", "https://sprinto.com"],
    },
    "emergent-labs": {
        "source_urls": ["https://emergent.sh/about-us"],
    },
    "hevo-data": {
        "source_urls": ["https://www.peakxv.com/companies/hevo-data/", "https://hevodata.com"],
    },
    "atlan": {
        "source_urls": ["https://www.peakxv.com/companies/atlan/", "https://atlan.com/about/"],
    },
    "decentro": {
        "source_urls": ["https://www.ycombinator.com/companies/decentro", "https://decentro.tech"],
    },
    "cashfree": {
        "source_urls": ["https://www.ycombinator.com/companies/cashfree", "https://www.cashfree.com"],
    },
    "juspay": {
        "source_urls": ["https://juspay.io/about", "https://juspay.io"],
    },
    "karbon-card": {
        "source_urls": ["https://www.ycombinator.com/companies/karbon-card", "https://www.karboncard.com/about"],
    },
    "kodo": {
        "website": "https://www.kodo.com",
        "source_urls": ["https://www.ycombinator.com/companies/kodo", "https://www.kodo.com"],
    },
    "smallcase": {
        "source_urls": ["https://www.peakxv.com/companies/smallcase/", "https://www.smallcase.com/about"],
    },
    "fi-money": {
        "source_urls": ["https://fi.money/about", "https://fi.money"],
    },
    "scapia": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/scapia", "https://www.peakxv.com/companies/scapia/"],
    },
    "plum": {
        "source_urls": ["https://www.peakxv.com/companies/plum/", "https://www.plumhq.com"],
    },
    "loop-health": {
        "source_urls": ["https://www.ycombinator.com/companies/loop-health", "https://www.loophealth.com/our-story"],
    },
    "orange-health-labs": {
        "source_urls": ["https://www.ycombinator.com/companies/orange-health", "https://www.orangehealth.in"],
    },
    "dozee": {
        "website": "https://www.dozeehealth.ai",
        "source_urls": ["https://www.dozeehealth.ai/about-us", "https://www.dozeehealth.ai"],
    },
    "khatabook": {
        "source_urls": ["https://www.ycombinator.com/companies/khatabook", "https://www.peakxv.com/companies/khatabook/"],
    },
    "factors-ai": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/factors-ai", "https://www.factors.ai"],
    },
    "everstage": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/everstage", "https://www.everstage.com"],
    },
    "superops-ai": {
        "source_urls": ["https://superops.com/about-us", "https://www.elevationcapital.com/portfolio/superops"],
    },
    "darwinbox": {
        "source_urls": ["https://www.peakxv.com/companies/darwinbox/", "https://darwinbox.com"],
    },
    "keka": {
        "source_urls": ["https://en.wikipedia.org/wiki/Keka_HR", "https://www.keka.com"],
    },
    "sarla-aviation": {
        "source_urls": ["https://en.wikipedia.org/wiki/Sarla_Aviation", "https://www.sarla-aviation.com"],
    },
    "alt-mobility": {
        "source_urls": ["https://alt-mobility.com/about-us", "https://www.alt-mobility.com"],
    },
    "battery-smart": {
        "source_urls": ["https://www.batterysmart.in/aboutUs", "https://www.batterysmart.in"],
    },
    "agnikul": {
        "source_urls": ["https://en.wikipedia.org/wiki/AgniKul_Cosmos", "https://agnikul.in/who-we-are/"],
    },
    "pixxel": {
        "source_urls": ["https://en.wikipedia.org/wiki/Pixxel", "https://www.pixxel.space"],
    },
    "gokwik": {
        "source_urls": ["https://www.gokwik.co/about", "https://www.peakxv.com/companies/gokwik/"],
    },
    "ultrahuman": {
        "source_urls": ["https://en.wikipedia.org/wiki/Ultrahuman", "https://www.ultrahuman.com"],
    },
    "porter": {
        "source_urls": ["https://en.wikipedia.org/wiki/Porter_(company)", "https://www.peakxv.com/companies/porter/"],
    },
    "bureau-id": {
        "source_urls": ["https://bureau.id/company", "https://www.bureau.id"],
    },
    "idfy": {
        "source_urls": ["https://www.idfy.com/team-overview/", "https://www.idfy.com/idfy-story/"],
    },
    "toddle": {
        "source_urls": ["https://www.peakxv.com/companies/toddle/", "https://www.toddleapp.com"],
    },
    "invideo": {
        "source_urls": ["https://www.peakxv.com/companies/invideo/", "https://invideo.io"],
    },
    "vance": {
        "source_urls": ["https://www.ycombinator.com/companies/aspora", "https://aspora.com"],
    },
    "gnani-ai": {
        "source_urls": ["https://www.gnani.ai/about-us", "https://www.gnani.ai"],
    },
    "requestly": {
        "source_urls": ["https://www.ycombinator.com/companies/requestly", "https://requestly.com"],
    },
    "wingify": {
        "source_urls": ["https://wingify.com/company/leadership/", "https://wingify.com/company/about-us/"],
    },
    "digitalpaani": {
        "source_urls": ["https://www.digitalpaani.com/about-us/"],
    },
    "string-bio": {
        "source_urls": ["https://www.stringbio.com/leadership.html"],
    },
    "druva": {
        "source_urls": ["https://en.wikipedia.org/wiki/Druva", "https://www.druva.com"],
    },
    "icertis": {
        "source_urls": ["https://en.wikipedia.org/wiki/Icertis", "https://www.icertis.com"],
    },
    "hyperverge": {
        "source_urls": ["https://hyperverge.co/about-us/"],
    },
    "yellow-ai": {
        "source_urls": ["https://en.wikipedia.org/wiki/Yellow.ai", "https://yellow.ai"],
    },
    "routerplus": {
        "website": "https://routerplus.com",
        "hiring_url": "https://www.ycombinator.com/companies/routerplus",
        "fit_rationale": "YC F26 AI inference routing startup founded by IIT Bombay alumni with Bengaluru/India roots.",
        "traction_signal": "Y Combinator F26 batch.",
        "source_urls": ["https://www.ycombinator.com/companies/routerplus", "https://routerplus.com"],
    },
    "lab0": {
        "website": "https://lab0.ai",
        "hiring_url": "https://www.ycombinator.com/companies/lab0",
        "fit_rationale": "YC P26 Bengaluru agentic software implementation startup founded by IIT Bombay and IIT Madras alumni.",
        "traction_signal": "Y Combinator P26 batch.",
        "source_urls": ["https://www.ycombinator.com/companies/lab0", "https://lab0.ai"],
    },
}

REMOVE_FOUNDER_IDS = {
    "abhishek-agarwal-tf",
    "ankhush-jain",
    "saikiran-chandha",
    "ankit-dudeja",
    "varun-gupta-gokwik",
    "amrit-singh",
    "anthony-rajamanickam",
    # Not listed on the cited public About/YC/Leadership pages opened during Task 2:
    "akshat-mandloi",
    "abhishek-asawa",
    "amit-jangir",
    "jayakumar-karumbasalam",
    "paras-chopra",
}

ADD_FOUNDERS = [
    {
        "id": "abhishek-choudhary",
        "startup_id": "truefoundry",
        "name": "Abhishek Choudhary",
        "role": "Co-Founder",
        "bio_facts": ["Co-founder of TrueFoundry"],
        "education": [],
        "past_companies": [],
        "public_profile_url": "",
        "source_urls": ["https://en.wikipedia.org/wiki/TrueFoundry"],
        "verified": True,
    },
    {
        "id": "ankush-jain",
        "startup_id": "akto",
        "name": "Ankush Jain",
        "role": "Co-Founder & CTO",
        "bio_facts": ["Co-founder and CTO of API security platform Akto"],
        "education": [],
        "past_companies": [],
        "public_profile_url": "",
        "source_urls": ["https://www.akto.io/about"],
        "verified": True,
    },
    {
        "id": "vignesh-krishnakumar",
        "startup_id": "hyperverge",
        "name": "Vignesh Krishnakumar",
        "role": "Co-Founder & CTO",
        "bio_facts": ["Co-founder and CTO of HyperVerge", "IIT Madras alumnus"],
        "education": ["IIT Madras"],
        "past_companies": [],
        "public_profile_url": "",
        "source_urls": ["https://hyperverge.co/about-us/"],
        "verified": True,
    },
    {
        "id": "chirag-taneja",
        "startup_id": "gokwik",
        "name": "Chirag Taneja",
        "role": "Co-Founder & CEO",
        "bio_facts": ["Co-founder and CEO of GoKwik"],
        "education": [],
        "past_companies": [],
        "public_profile_url": "",
        "source_urls": ["https://www.gokwik.co/about", "https://www.peakxv.com/companies/gokwik/"],
        "verified": True,
    },
    {
        "id": "ryan-singh",
        "startup_id": "loop-health",
        "name": "Ryan Singh",
        "role": "Co-Founder & COO",
        "bio_facts": ["Co-founder and COO of Loop Health (YC W20)"],
        "education": [],
        "past_companies": [],
        "public_profile_url": "",
        "source_urls": ["https://www.ycombinator.com/companies/loop-health"],
        "verified": True,
    },
    {
        "id": "rajoshi-ghosh",
        "startup_id": "hasura",
        "name": "Rajoshi Ghosh",
        "role": "Co-Founder",
        "bio_facts": ["Co-founder of Hasura"],
        "education": [],
        "past_companies": [],
        "public_profile_url": "",
        "source_urls": ["https://hasura.io"],
        "verified": True,
    },
    {
        "id": "alok-bishoyi",
        "startup_id": "routerplus",
        "name": "Alok Bishoyi",
        "role": "Founder & CEO",
        "bio_facts": ["Founder and CEO of RouterPlus (YC F26)", "Previously Managing Director at AWL Inc"],
        "education": ["IIT Bombay"],
        "past_companies": ["AWL Inc"],
        "public_profile_url": "",
        "source_urls": ["https://www.ycombinator.com/companies/routerplus"],
        "verified": True,
    },
    {
        "id": "lakshmi-narayana-chappidi",
        "startup_id": "routerplus",
        "name": "Lakshmi Narayana Chappidi",
        "role": "Founder & CTO",
        "bio_facts": ["Founder and CTO of RouterPlus (YC F26)", "Previously CTO at Trupeer AI"],
        "education": ["IIT Bombay"],
        "past_companies": ["Trupeer AI"],
        "public_profile_url": "",
        "source_urls": ["https://www.ycombinator.com/companies/routerplus"],
        "verified": True,
    },
    {
        "id": "onkar-borade",
        "startup_id": "lab0",
        "name": "Onkar Borade",
        "role": "Founder & CEO",
        "bio_facts": ["Founder and CEO of Lab0 (YC P26)", "IIT Bombay CSE alumnus"],
        "education": ["IIT Bombay"],
        "past_companies": ["Oracle"],
        "public_profile_url": "",
        "source_urls": ["https://www.ycombinator.com/companies/lab0"],
        "verified": True,
    },
    {
        "id": "lakshya-gupta",
        "startup_id": "lab0",
        "name": "Lakshya Gupta",
        "role": "Founder & CTO",
        "bio_facts": ["Co-founder and CTO of Lab0 (YC P26)"],
        "education": ["IIT Bombay"],
        "past_companies": ["Emergent", "Cohesity"],
        "public_profile_url": "",
        "source_urls": ["https://www.ycombinator.com/companies/lab0"],
        "verified": True,
    },
    {
        "id": "sujay-srivastava",
        "startup_id": "lab0",
        "name": "Sujay Srivastava",
        "role": "Co-Founder",
        "bio_facts": ["Co-founder of Lab0 (YC P26)", "IIT Madras Quantum Computing grad"],
        "education": ["IIT Madras"],
        "past_companies": [],
        "public_profile_url": "",
        "source_urls": ["https://www.ycombinator.com/companies/lab0"],
        "verified": True,
    },
]

# Education, past_companies, and exact source_urls updates for existing founders
# ONLY populated from verified public pages and search citations.
FOUNDER_PATCHES = {
    "pranay-prateek": {
        "education": ["IIT Madras"],
        "past_companies": ["Microsoft", "TapDiscover"],
        "source_urls": ["https://www.ycombinator.com/companies/signoz"],
    },
    "ankit-nayan": {
        "education": ["IIT Delhi"],
        "past_companies": ["Citi"],
        "source_urls": ["https://www.ycombinator.com/companies/signoz"],
    },
    "jaspreet-singh": {
        "education": ["Manipal Institute of Technology"],
        "past_companies": ["Veritas Software"],
        "source_urls": ["https://en.wikipedia.org/wiki/Druva"],
    },
    "milind-borate": {
        "education": ["COEP Pune"],
        "past_companies": ["Veritas Software"],
        "source_urls": ["https://en.wikipedia.org/wiki/Druva"],
    },
    "manish-jethani": {
        "education": ["IIT Roorkee"],
        "past_companies": ["SpoonJoy", "Grofers"],
        "source_urls": ["https://www.peakxv.com/companies/hevo-data/"],
    },
    "sourabh-agarwal": {
        "education": ["IIT Roorkee"],
        "past_companies": ["SpoonJoy", "Unbxd", "Flipkart"],
        "source_urls": ["https://www.peakxv.com/companies/hevo-data/"],
    },
    "sahil-kini": {
        "education": ["IIT Madras"],
        "past_companies": ["McKinsey", "Aadhaar / IndiaStack", "Aspada"],
    },
    "nikhil-kumar": {
        "education": ["VIT Vellore"],
        "past_companies": ["iSPIRT", "Exotel", "Tally"],
    },
    "prukalpa-sankar": {
        "past_companies": ["SocialCops"],
        "source_urls": ["https://prukalpa.com", "https://www.peakxv.com/companies/atlan/"],
    },
    "varun-banka": {
        "past_companies": ["SocialCops"],
        "source_urls": ["https://www.peakxv.com/companies/atlan/"],
    },
    "nikunj-bajaj": {
        "education": ["IIT Kharagpur", "UC Berkeley"],
        "past_companies": ["Meta"],
        "source_urls": ["https://en.wikipedia.org/wiki/TrueFoundry"],
    },
    "anuraag-gutgutia": {
        "past_companies": ["WorldQuant"],
        "source_urls": ["https://en.wikipedia.org/wiki/TrueFoundry"],
    },
    "soham-ganatra": {
        "education": ["IIT Bombay"],
        "past_companies": ["Cogno AI", "Bureau"],
        "source_urls": ["https://www.elevationcapital.com/portfolio/composio"],
    },
    "karan-vaidya": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/composio"],
    },
    "akash-sinha": {
        "education": ["IIIT Hyderabad"],
        "past_companies": ["Amazon", "BankBazaar"],
        "source_urls": ["https://www.ycombinator.com/companies/cashfree"],
    },
    "reeju-datta": {
        "education": ["IIT Kharagpur"],
        "source_urls": ["https://www.ycombinator.com/companies/cashfree"],
    },
    "vivek-raghavan": {
        "education": ["IIT Delhi", "Carnegie Mellon University"],
        "past_companies": ["AI4Bharat", "EkStep"],
        "source_urls": ["https://en.wikipedia.org/wiki/Sarvam_AI"],
    },
    "pratyush-kumar": {
        "source_urls": ["https://en.wikipedia.org/wiki/Sarvam_AI"],
    },
    "sudarshan-kamath": {
        "education": ["IIT Guwahati"],
        "source_urls": ["https://www.smallest.ai/about"],
    },
    "akshat-mandloi": {
        "education": ["IIT Guwahati"],
        "source_urls": ["https://www.smallest.ai/about"],
    },
    "maitreya-wagh": {
        "education": ["IIT Delhi"],
        "past_companies": ["Camp K12"],
        "source_urls": ["https://www.ycombinator.com/companies/bolna-ai"],
    },
    "prateek-sachan": {
        "past_companies": ["Zomato", "Tata 1MG", "BrowserStack", "Atlassian"],
        "source_urls": ["https://www.ycombinator.com/companies/bolna-ai"],
    },
    "rohit-agarwal-portkey": {
        "education": ["BITS Pilani"],
        "past_companies": ["Framebench", "Freshworks"],
    },
    "swapnil-jain-observe": {
        "education": ["IIT Delhi"],
        "past_companies": ["Twitter", "Google"],
    },
    "ganesh-gopalan": {
        "education": ["ISB"],
        "past_companies": ["Texas Instruments", "IBM", "Sapient"],
        "source_urls": ["https://www.gnani.ai/about-us"],
    },
    "ananth-nagaraj": {
        "past_companies": ["Texas Instruments", "Kyocera"],
        "source_urls": ["https://www.gnani.ai/about-us"],
    },
    "prashant-warier": {
        "education": ["IIT Delhi", "Georgia Tech"],
        "past_companies": ["Fractal Analytics", "SAP"],
    },
    "tathagato-rai-dastidar": {
        "education": ["IIT Kharagpur"],
        "past_companies": ["Yahoo", "American Express", "National Semiconductor"],
    },
    "kedar-kulkarni": {
        "education": ["IIT Madras"],
        "past_companies": ["Lema Labs"],
        "source_urls": ["https://hyperverge.co/about-us/"],
    },
    "srikrishna-swaminathan": {
        "education": ["RV College of Engineering", "IIM Calcutta"],
        "source_urls": ["https://www.elevationcapital.com/portfolio/factors-ai"],
    },
    "nikita-navral": {
        "education": ["IIT Delhi"],
    },
    "akshay-deo": {
        "education": ["PICT Pune"],
        "source_urls": ["https://www.elevationcapital.com/portfolio/maxim-ai"],
    },
    "vaibhavi-gangwar": {
        "education": ["IIT Delhi", "Wharton"],
        "source_urls": ["https://www.elevationcapital.com/portfolio/maxim-ai"],
    },
    "deepanshu-arora": {
        "education": ["IIT Kanpur"],
        "past_companies": ["McKinsey"],
        "source_urls": ["https://www.peakxv.com/companies/toddle/"],
    },
    "sachin-jain": {
        "past_companies": ["Adobe", "Google", "Blinkit"],
        "source_urls": ["https://www.ycombinator.com/companies/requestly"],
    },
    "prashant-mahajan": {
        "past_companies": ["Paytm", "Tokopedia"],
    },
    "girish-redekar": {
        "education": ["IIT Madras"],
        "past_companies": ["Recruiterbox", "HSBC"],
        "source_urls": ["https://www.elevationcapital.com/portfolio/sprinto"],
    },
    "raghuveer-kancherla": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/sprinto"],
    },
    "ranjan-reddy": {
        "education": ["Harvard Business School"],
        "past_companies": ["Boku", "Qubecell"],
        "source_urls": ["https://bureau.id/company"],
    },
    "aayush-ghosh-choudhury": {
        "education": ["IIT Ropar", "ISB"],
        "past_companies": ["McKinsey"],
    },
    "ankita-gupta": {
        "education": ["IIT Roorkee", "Dartmouth Tuck"],
        "past_companies": ["CleverTap", "VMware", "LinkedIn"],
        "source_urls": ["https://www.akto.io/about"],
    },
    "rahul-sasi": {
        "past_companies": ["Citrix", "iSIGHT Partners"],
    },
    "abhishek-nayak": {
        "education": ["BITS Pilani"],
        "past_companies": ["Bicycle AI"],
        "source_urls": ["https://www.appsmith.com/about-us"],
    },
    "arpit-mohan": {
        "education": ["BITS Pilani"],
        "past_companies": ["Bicycle AI"],
        "source_urls": ["https://www.appsmith.com/about-us"],
    },
    "vamsi-kurama": {
        "education": ["Aditya Engineering College"],
    },
    "akash-anand": {
        "education": ["IIT Madras"],
        "source_urls": ["https://www.ycombinator.com/companies/clueso"],
    },
    "prajwal-prakash": {
        "source_urls": ["https://www.ycombinator.com/companies/clueso"],
    },
    "neel-balar": {
        "source_urls": ["https://www.ycombinator.com/companies/clueso"],
    },
    "sujith-narayanan": {
        "education": ["IIT Madras", "IIM Ahmedabad"],
        "past_companies": ["Google Pay", "Google"],
        "source_urls": ["https://fi.money/about"],
    },
    "sumit-gwalani": {
        "past_companies": ["Google"],
        "source_urls": ["https://fi.money/about"],
    },
    "vasanth-kamath": {
        "source_urls": ["https://www.peakxv.com/companies/smallcase/"],
    },
    "rohan-gupta": {
        "source_urls": ["https://www.peakxv.com/companies/smallcase/"],
    },
    "anugrah-shrivastava": {
        "source_urls": ["https://www.peakxv.com/companies/smallcase/"],
    },
    "anil-goteti": {
        "education": ["IIT Madras", "UIUC", "Kellogg"],
        "past_companies": ["Flipkart", "Protonn", "McKinsey"],
        "source_urls": ["https://www.elevationcapital.com/portfolio/scapia"],
    },
    "srikrishnan-ganesan": {
        "education": ["Anna University", "IIM Bangalore"],
        "past_companies": ["Freshworks", "Konotor"],
    },
    "siva-rajamani": {
        "education": ["CEG Anna University", "ISB"],
        "source_urls": ["https://www.elevationcapital.com/portfolio/everstage"],
    },
    "vivek-suriyamoorthy": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/everstage"],
    },
    "prabhu-ramachandran": {
        "education": ["University of Madras"],
    },
    "arvind-parthiban": {
        "education": ["Anna University"],
        "source_urls": ["https://superops.com/about-us"],
    },
    "jayant-paleti": {
        "education": ["IIT Madras", "IIM Lucknow"],
        "past_companies": ["EY", "Deloitte"],
        "source_urls": ["https://www.peakxv.com/companies/darwinbox/"],
    },
    "chaitanya-peddi": {
        "source_urls": ["https://www.peakxv.com/companies/darwinbox/"],
    },
    "vijay-yalamanchili": {
        "education": ["JNTUH", "University of Delaware"],
        "past_companies": ["Microsoft", "Technovert"],
        "source_urls": ["https://en.wikipedia.org/wiki/Keka_HR"],
    },
    "samir-bodas": {
        "education": ["UT Austin", "Wharton"],
        "past_companies": ["Microsoft", "Aztecsoft"],
        "source_urls": ["https://en.wikipedia.org/wiki/Icertis"],
    },
    "monish-darda": {
        "source_urls": ["https://en.wikipedia.org/wiki/Icertis"],
    },
    "krishna-depura": {
        "education": ["IIT Roorkee", "ISB"],
        "past_companies": ["Microsoft", "PubMatic"],
    },
    "vijay-rayapati": {
        "past_companies": ["Nutanix", "Minjar"],
    },
    "kiran-darisi": {
        "education": ["SVU Tirupati"],
        "past_companies": ["Freshworks", "Zoho"],
    },
    "parth-garg": {
        "education": ["Stanford University"],
        "source_urls": ["https://www.ycombinator.com/companies/aspora"],
    },
    "mukesh-bansal": {
        "education": ["IIT Kanpur"],
        "past_companies": ["Myntra", "Cure.fit"],
        "source_urls": ["https://www.nuplay.ai/company", "https://en.wikipedia.org/wiki/Mukesh_Bansal"],
    },
    "nishant-modak": {
        "source_urls": ["https://www.peakxv.com/companies/last9/"],
    },
    "piyush-verma": {
        "source_urls": ["https://www.peakxv.com/companies/last9/"],
    },
    "abhishek-poddar": {
        "source_urls": ["https://www.peakxv.com/companies/plum/"],
    },
    "saurabh-arora": {
        "source_urls": ["https://www.peakxv.com/companies/plum/"],
    },
    "pranav-goel": {
        "source_urls": ["https://en.wikipedia.org/wiki/Porter_(company)"],
    },
    "sanket-shah": {
        "source_urls": ["https://www.peakxv.com/companies/invideo/"],
    },
    "ravish-naresh": {
        "source_urls": ["https://www.ycombinator.com/companies/khatabook", "https://www.peakxv.com/companies/khatabook/"],
    },
    "jaideep-poonia": {
        "source_urls": ["https://www.peakxv.com/companies/khatabook/"],
    },
    "ankur-edkie": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/murf-ai"],
    },
    "sneha-roy": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/murf-ai"],
    },
    "divyanshu-pandey": {
        "source_urls": ["https://www.elevationcapital.com/portfolio/murf-ai"],
    },
    "pranav-raj-s": {
        "name": "Pranav Raj",
        "source_urls": ["https://www.ycombinator.com/companies/chatwoot"],
    },
    "sojan-jose": {
        "source_urls": ["https://www.ycombinator.com/companies/chatwoot"],
    },
    "rohit-taneja": {
        "source_urls": ["https://www.ycombinator.com/companies/decentro"],
    },
    "pei-fu-hsieh": {
        "past_companies": ["McKinsey", "Kleiner Perkins"],
        "source_urls": ["https://www.ycombinator.com/companies/karbon-card"],
    },
    "deepti-sanghi": {
        "source_urls": ["https://www.ycombinator.com/companies/kodo"],
    },
    "tarun-bhambra": {
        "source_urls": ["https://www.ycombinator.com/companies/orange-health"],
    },
    "dhruv-gupta": {
        "source_urls": ["https://www.ycombinator.com/companies/orange-health"],
    },
    "mayank-kale": {
        "source_urls": ["https://www.ycombinator.com/companies/loop-health"],
    },
    "vimal-kumar": {
        "source_urls": ["https://juspay.io/about"],
    },
    "sheetal-lalwani": {
        "source_urls": ["https://juspay.io/about"],
    },
    "ashok-hariharan": {
        "source_urls": ["https://www.idfy.com/team-overview/"],
    },
    "mudit-dandwate": {
        "source_urls": ["https://www.dozeehealth.ai/about-us"],
    },
    "gaurav-parchani": {
        "source_urls": ["https://www.dozeehealth.ai/about-us"],
    },
    "ezhil-subbian": {
        "source_urls": ["https://www.stringbio.com/leadership.html"],
    },
    "srinath-ravichandran": {
        "source_urls": ["https://en.wikipedia.org/wiki/AgniKul_Cosmos"],
    },
    "moin-spm": {
        "source_urls": ["https://en.wikipedia.org/wiki/AgniKul_Cosmos"],
    },
    "awais-ahmed": {
        "source_urls": ["https://en.wikipedia.org/wiki/Pixxel"],
    },
    "kshitij-khandelwal": {
        "source_urls": ["https://en.wikipedia.org/wiki/Pixxel"],
    },
    "adrian-schmidt": {
        "source_urls": ["https://en.wikipedia.org/wiki/Sarla_Aviation"],
    },
    "rakesh-gaonkar": {
        "source_urls": ["https://en.wikipedia.org/wiki/Sarla_Aviation"],
    },
    "mohit-kumar": {
        "source_urls": ["https://en.wikipedia.org/wiki/Ultrahuman"],
    },
    "vatsal-singhal": {
        "source_urls": ["https://en.wikipedia.org/wiki/Ultrahuman"],
    },
    "raghu-ravinutala": {
        "source_urls": ["https://en.wikipedia.org/wiki/Yellow.ai"],
    },
    "rashid-khan": {
        "source_urls": ["https://en.wikipedia.org/wiki/Yellow.ai"],
    },
}
