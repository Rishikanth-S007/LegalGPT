"""Generate data/legal_dataset.jsonl for scripts/build_kb.py.

Every record is one (situation -> answer) pair. Answers are hand-written per GROUP of situations,
not per category, so "acid attack" and "slap" no longer share a template, and each group names its
own sections, penalties, next steps and risk level.

Law as reviewed on LAST_REVIEWED. Criminal law cites the Bharatiya Nyaya Sanhita (BNS), the
Bharatiya Nagarik Suraksha Sanhita (BNSS) and the Bharatiya Sakshya Adhiniyam, which replaced the IPC,
CrPC and Evidence Act on 1 July 2024. See SOURCES.md for what was checked and what still needs a
second look. Re-review before relying on any section number or penalty.

The output is deterministic (no random sampling), every situation appears exactly once, and the
answer text keeps the "**Label:** value" layout that scripts/build_kb.py parses.

Run from backend/:
    python scripts/generate_legal_data.py
    python scripts/build_kb.py
"""
import json
import os
import re
import sys

LAST_REVIEWED = "21 December 2026"
DISCLAIMER = (
    "AI-generated guidance based on the law as reviewed in December 2026. It is not legal advice; "
    "confirm sections and penalties with a licensed advocate before acting."
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(BASE_DIR, "..", "data", "legal_dataset.jsonl")

GROUPS = [
    {
        "key": "theft",
        "category": "Theft/Robbery",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 303, 305, 306"
        ),
        "helpline": "100 / 112 (Police)",
        "risk": "Medium",
        "position": (
            "Taking movable property out of someone's possession without consent and with dishonest "
            "intent is theft under BNS Section 303 (up to 3 years, or a fine, or both). The punishment "
            "goes up to 7 years and a fine when the theft is from a dwelling house, a vehicle or a place "
            "of worship (Section 305), or by a clerk or servant from the person who employs them (Section "
            "306). Theft is a cognizable offence: the police can register an FIR without a magistrate's "
            "order, and you can lodge it at any police station (a Zero FIR) or online where your state "
            "offers e-FIR."
        ),
        "outcome": (
            "Recovery and prosecution depend on identifying the thief, and a prompt FIR with serial "
            "numbers, photographs and CCTV makes both more likely."
        ),
        "steps": [
            "File an FIR at the nearest police station (any station must record it) and ask for a free copy",
            "List what was taken with bills, serial or IMEI numbers and photographs",
            "Preserve CCTV footage and note down witnesses before the footage is overwritten",
            "Block stolen phones, SIM cards and bank cards at once and inform your insurer if the item was insured",
        ],
        "situations": [
            "My neighbor stole my bicycle from my porch.",
            "My servant stole cash from my drawer while I was away.",
            "A thief broke into my house and took electronic items.",
            "They stole my wallet at the market.",
            "My car was stolen from the parking lot.",
            "My laptop was taken from my classroom.",
            "Someone stole my jewelry box from my cupboard.",
            "I caught someone stealing my bicycle at midnight.",
        ],
    },
    {
        "key": "robbery",
        "category": "Theft/Robbery",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 304, 309, 310, 311"
        ),
        "helpline": "100 / 112 (Police)",
        "risk": "High",
        "position": (
            "Seizing property suddenly or by force from a person is snatching (BNS Section 304, up to 3 "
            "years and a fine). Theft or extortion committed with violence, or with the fear of death or "
            "hurt, is robbery (Section 309, rigorous imprisonment up to 10 years and a fine), and robbery "
            "by five or more persons together is dacoity (Section 310). If a deadly weapon is used, or "
            "grievous hurt is caused or attempted during a robbery, Section 311 requires at least 7 "
            "years. These are cognizable offences: report them immediately."
        ),
        "outcome": (
            "Serious prosecution is likely when the attackers are identified; a fast FIR with "
            "descriptions, vehicle numbers and CCTV is what makes that possible."
        ),
        "steps": [
            "Move to a safe place and call 112 or 100",
            "Get medical attention if you were hurt and keep the injury report",
            "File an FIR describing the attackers, any weapon, the vehicle number and the direction they fled",
            "Block stolen phones, cards and SIMs and preserve nearby CCTV footage",
        ],
        "situations": [
            "A group of people robbed the local grocery store at night.",
            "Someone snatched my gold chain while I was walking home.",
            "A neighbor snatched my gold chain during a festival.",
            "A man pulled out a knife and took my phone near the bus stand.",
            "Two men on a bike snatched my phone and sped away.",
            "Armed men looted a jewellery shop in the evening.",
        ],
    },
    {
        "key": "hurt",
        "category": "Assault/Physical Harm",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 115, 117, 118, 130, 351"
        ),
        "helpline": "100 / 112 (Police)",
        "risk": "Medium",
        "position": (
            "Voluntarily causing bodily pain or injury is 'hurt' (BNS Section 115): up to 1 year, or a "
            "fine up to ₹10,000, or both for simple hurt. Grievous hurt, such as a fracture or a serious "
            "injury, is punished under Section 117 (up to 7 years and a fine), and hurt caused with a "
            "weapon or dangerous means falls under Section 118. Using force without injury, or a gesture "
            "that makes you fear force, is assault (Section 130), and threats are criminal intimidation "
            "(Section 351). Serious injuries must be registered as an FIR. If the police record only a "
            "non-cognizable report for simple hurt, you can file a complaint directly before a "
            "Magistrate."
        ),
        "outcome": (
            "Simple hurt often ends in a fine or a settlement, while grievous hurt and weapon cases go to "
            "trial with real prison terms; the medical report decides how the case is classified."
        ),
        "steps": [
            "Get medical attention first and ask the hospital for the medico-legal report (MLC), which is your key evidence",
            "Report to the police on 112 or 100; for a serious injury insist on an FIR, and for simple hurt ask for a stamped copy of your written complaint",
            "Photograph injuries and note witnesses; keep torn clothes or any weapon untouched",
            "If the police record only a non-cognizable report, file a complaint before the Magistrate with a lawyer or legal aid",
        ],
        "situations": [
            "A stranger slapped me during a heated argument in public.",
            "My landlord physically assaulted me for late rent.",
            "Someone hit me with a stick, causing a bone fracture.",
            "My boss slapped me in front of colleagues at work.",
            "A colleague punched me during an office dispute.",
            "Someone kicked me in a road rage incident.",
            "My neighbor physically hurt me over a parking issue.",
            "I was slapped by a customer at my workplace.",
            "A senior officer hit me for being late.",
            "A man hit me on the head with a rod during a quarrel over a parking spot.",
            "My employer's driver punched me and threatened to kill me if I complained.",
        ],
    },
    {
        "key": "acid",
        "category": "Assault/Physical Harm",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 124(1), 124(2)"
        ),
        "helpline": "100 / 112 (Police) / 108 (Ambulance)",
        "risk": "High",
        "position": (
            "Causing permanent or partial damage, burns or disfigurement by acid is punished by BNS "
            "Section 124(1) with imprisonment of at least 10 years, which can extend to life, plus a fine "
            "that must be just and reasonable to meet the victim's medical expenses and is paid to the "
            "victim. Throwing or attempting to throw acid, even if no injury results, is punished by "
            "Section 124(2) with 5 to 7 years and a fine. Acid attack is a cognizable offence, public and "
            "private hospitals must give first aid and treatment free of cost, and the Supreme Court has "
            "regulated the over-the-counter sale of acid."
        ),
        "outcome": (
            "Convictions carry long mandatory sentences; early medical records and a prompt FIR matter "
            "for both the case and the compensation claim."
        ),
        "steps": [
            "Rinse the burn under running water for 15 to 20 minutes and get to a hospital at once (call 108)",
            "Report to the police on 112 or 100 and give the attacker's name and description; an FIR is mandatory",
            "Keep the hospital records and photographs, because they support the compensation claim",
            "Apply for compensation under your state's victim compensation scheme through the District Legal Services Authority (NALSA legal aid line 15100)",
        ],
        "situations": [
            "Someone threw acid on my sister's face outside her college.",
            "A man attacked my neighbour with acid after she refused his proposal.",
            "Acid was thrown at me during a dispute over land.",
        ],
    },
    {
        "key": "rape",
        "category": "Rape/Sexual Assault",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 63, 64, 65, 66, 70, 72"
        ),
        "helpline": "112 / 1091 (Women Helpline) / 181",
        "risk": "High",
        "position": (
            "Rape is defined in BNS Section 63 and punished by Section 64 with rigorous imprisonment of "
            "at least 10 years, which can extend to life, and a fine. Punishment is heavier where the "
            "victim is under 16 or 12 (Section 65), where the victim dies or is left in a persistent "
            "vegetative state (Section 66) and for gang rape (Section 70). Consent obtained through fear, "
            "or from a person unable to understand because of unsoundness of mind or intoxication, is not "
            "consent. The police must register an FIR at any police station (a Zero FIR), a woman officer "
            "should record a woman's statement, and publishing the victim's identity is an offence "
            "(Section 72)."
        ),
        "outcome": (
            "Cases proceed on the survivor's statement and medical and forensic evidence; reporting early "
            "preserves that evidence, but a delayed report does not defeat the case."
        ),
        "steps": [
            "Go to a safe place and call 112 or 1091; you can report at any police station",
            "Get a medical examination as soon as you can, at a government or private hospital, where treatment is free",
            "Keep clothing and messages as they are and do not delete anything",
            "Contact the District Legal Services Authority or a One Stop Centre (Sakhi) for counselling and a free lawyer",
        ],
        "situations": [
            "A woman was sexually assaulted by a known person in her office.",
            "I want to know the punishment for rape in India.",
            "Someone forced themselves on me after a party.",
            "A girl was drugged and raped during a trip.",
            "A colleague raped me after an office dinner and now threatens to ruin my reputation if I speak.",
        ],
    },
    {
        "key": "pocso",
        "category": "Rape/Sexual Assault",
        "law": (
            "Protection of Children from Sexual Offences (POCSO) Act, 2012: Sections 3-12, 14-15, 19; BNS "
            "Sections 64, 65"
        ),
        "helpline": "1098 (Childline) / 112",
        "risk": "High",
        "position": (
            "A child is anyone under 18, and a child's consent is irrelevant. The POCSO Act punishes "
            "penetrative sexual assault (Sections 3-4: at least 10 years, up to life, and at least 20 "
            "years if the child is under 16), aggravated penetrative sexual assault such as by a teacher, "
            "relative or other person in authority (Sections 5-6: at least 20 years up to life or death), "
            "sexual assault (Sections 7-8: 3 to 5 years), sexual harassment of a child (Sections 11-12: "
            "up to 3 years) and using a child for pornography or storing child sexual abuse material "
            "(Sections 13-15). Anyone who knows of such abuse must report it (Section 19), and failing to "
            "do so is itself an offence. The child's identity is protected and the case is tried in a "
            "special court."
        ),
        "outcome": (
            "Cases are fast-tracked in special courts and the child's statement is recorded in a "
            "child-friendly way; prompt reporting by an adult is the decisive step."
        ),
        "steps": [
            "Call Childline 1098 or 112, or go to the nearest police station or Special Juvenile Police Unit; the police must register an FIR",
            "Get the child examined by a registered doctor with a parent or trusted adult present",
            "Do not question the child repeatedly or confront the accused; leave the statement to trained officers and counsellors",
            "Inform the school or institution head and the Child Welfare Committee, and you can also use the NCPCR POCSO e-Box",
        ],
        "situations": [
            "A minor girl was abused by a family relative.",
            "What is the POCSO Act for child protection?",
            "A 10-year-old boy was subject to inappropriate touching by a teacher.",
            "My friend's daughter disclosed sexual abuse by an uncle.",
            "A case of aggravated sexual assault on a minor under 12 was reported.",
            "An adolescent faces repeated sexual harassment by landlord.",
            "A teacher sent explicit messages to a student.",
            "Sexual assault by an authority figure in a boarding school.",
            "Neighbor molested a child during a birthday party.",
            "I need the law on child sexual exploitation material.",
            "A tuition teacher touched my 13-year-old son inappropriately and told him to keep it secret.",
        ],
    },
    {
        "key": "harassment",
        "category": "Rape/Sexual Assault",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 74, 75, 77, 78, 79; Information Technology "
            "Act, 2000: Sections 66E, 67, 67A"
        ),
        "helpline": "112 / 1091 (Women Helpline) / 1930 (Cybercrime)",
        "risk": "Medium",
        "position": (
            "Assaulting or using criminal force on a woman with intent to outrage her modesty is punished "
            "by BNS Section 74 with 1 to 5 years and a fine. Unwelcome physical contact, a demand for "
            "sexual favours, showing pornography against her will, or sexual remarks is sexual harassment "
            "(Section 75: up to 3 years for contact or demands, up to 1 year for remarks). Following or "
            "contacting a woman repeatedly despite clear disinterest, or monitoring her online activity, "
            "is stalking (Section 78: up to 3 years on a first conviction and up to 5 years after that). "
            "Capturing or sharing a woman's private images without consent is voyeurism (Section 77), "
            "publishing intimate or explicit material online also falls under the IT Act (Sections 66E, "
            "67 and 67A), and words or gestures meant to insult her modesty fall under Section 79."
        ),
        "outcome": (
            "Documented messages, call records and witnesses turn a complaint into a provable case; "
            "stalking and harassment charges are cognizable, so police can act without a magistrate's "
            "order."
        ),
        "steps": [
            "Save screenshots, call logs, messages and dates, and do not delete any chat",
            "File an FIR or e-FIR (any police station must record it, and a woman officer should take the statement); for online abuse also report at cybercrime.gov.in or call 1930",
            "Block the offender and use the platform's takedown tools for leaked images",
            "At work, complain to the Internal Committee under the POSH Act, 2013; in a college or university, to the Internal Complaints Committee under the UGC's 2015 sexual harassment regulations",
        ],
        "situations": [
            "A man tried to outrage my modesty in a crowded bus.",
            "A student was sexually harassed by a professor on campus.",
            "A stranger keeps following me on my way to work and messages me after I blocked him.",
            "A man filmed me in a changing room without my knowledge.",
            "A professor keeps sending me inappropriate messages and asking me to meet him alone.",
        ],
    },
    {
        "key": "murder",
        "category": "Murder/Homicide",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 101, 103, 105, 106(1)"
        ),
        "helpline": "100 / 112 (Police)",
        "risk": "High",
        "position": (
            "Causing death with the intention to kill, or knowing it is likely to cause death, is murder "
            "(BNS Section 101), punished with death or life imprisonment and a fine (Section 103(1)). "
            "Where five or more persons acting together kill on grounds such as race, caste, community, "
            "sex, language or personal belief (mob lynching), each member is liable to death or life "
            "imprisonment (Section 103(2)). Culpable homicide not amounting to murder is punished under "
            "Section 105 with life imprisonment, or with 5 to 10 years, and a fine. Causing death by a "
            "rash or negligent act is Section 106(1) (up to 5 years and a fine, or up to 2 years for a "
            "registered medical practitioner acting in a medical procedure). These are cognizable "
            "offences: the police must register an FIR, hold an inquest and send the body for a "
            "post-mortem."
        ),
        "outcome": (
            "Murder is tried before a Sessions Court; the cause of death, the weapon, witnesses and the "
            "sequence of events decide whether the charge is murder or culpable homicide."
        ),
        "steps": [
            "Call 112 and an ambulance (108) at once; if the person may be alive, medical help comes first",
            "Cooperate with the inquest and post-mortem and ask for copies of the FIR and the reports",
            "Do not disturb the scene, any weapon or CCTV footage, and note the names of witnesses",
            "Families can seek a public prosecutor, victim compensation and free legal aid through the District Legal Services Authority (15100)",
        ],
        "situations": [
            "A person intentionally killed his business rival.",
            "What are the charges for culpable homicide not amounting to murder?",
            "A mob lynched a person on suspicion of theft.",
            "My friend was stabbed to death in a fight.",
        ],
    },
    {
        "key": "attempt",
        "category": "Murder/Homicide",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 109, 110"
        ),
        "helpline": "100 / 112 (Police)",
        "risk": "High",
        "position": (
            "Attempting to murder is punished under BNS Section 109 with up to 10 years and a fine, and "
            "with life imprisonment if hurt is caused; a person already serving a life sentence can be "
            "punished with death or life imprisonment. An attempt to commit culpable homicide falls under "
            "Section 110. The offence is complete even if the victim survives, so the intention, the "
            "weapon used and the injuries are what the court examines. It is cognizable, and if you were "
            "injured the medico-legal report is central evidence."
        ),
        "outcome": (
            "A weapon, a clear threat or a pattern of violence supports an attempt-to-murder charge; the "
            "injuries and recovered weapon are usually the strongest evidence."
        ),
        "steps": [
            "Get medical treatment first and ask for the medico-legal report",
            "File an FIR describing the attacker, the weapon and where it happened",
            "Preserve bullet casings, damaged clothing and CCTV, and do not clean the scene",
            "If you fear retaliation, ask the police and the court about protection under the Witness Protection Scheme, 2018",
        ],
        "situations": [
            "Someone fired a gun at me but I survived.",
            "A man attacked me with a knife and tried to kill me over a land dispute.",
            "Someone poisoned my food but the doctors managed to save me.",
        ],
    },
    {
        "key": "drug_possession",
        "category": "Drug Trafficking",
        "law": (
            "Narcotic Drugs and Psychotropic Substances (NDPS) Act, 1985: Sections 20, 21, 22, 37, 42, "
            "50, 52A"
        ),
        "helpline": "112 / Local Police / Narcotics Control Bureau",
        "risk": "High",
        "position": (
            "Possessing, selling, transporting or smuggling narcotic drugs is punished by quantity: a "
            "'small' quantity can mean up to 1 year or a fine, an intermediate quantity up to 10 years, "
            "and a 'commercial' quantity 10 to 20 years with a heavy fine (for example Sections 20 and "
            "21). Offences are cognizable. Under Section 37 the strict bail bar applies only to offences "
            "involving a commercial quantity and to offences under Sections 19, 24 and 27A: there the "
            "court can grant bail only after hearing the Public Prosecutor and if it has reasonable "
            "grounds for believing that the accused is not guilty and is not likely to commit an offence "
            "while on bail. For smaller quantities bail is decided under the ordinary bail rules of the "
            "BNSS. The Act has safeguards for searches and "
            "seizures (Section 42, a search of the person in front of a Gazetted Officer or Magistrate "
            "under Section 50, and sampling before a Magistrate under Section 52A), and a failure to "
            "follow them is often central to a defence, including when drugs are planted to frame "
            "someone."
        ),
        "outcome": (
            "Outcomes depend heavily on the quantity recovered and on whether the search and seizure "
            "procedure was followed; early legal advice matters because bail can be restricted."
        ),
        "steps": [
            "If you are arrested, ask for the grounds in writing and insist on a search in front of a Gazetted Officer or Magistrate (Section 50)",
            "Contact a criminal lawyer or legal aid (15100) immediately, because bail is restricted for larger quantities",
            "Write down the time, place, witnesses and how the seizure and sampling were done",
            "To report drug sales, inform the local police or the Narcotics Control Bureau",
        ],
        "situations": [
            "Someone is selling ganja near a school campus.",
            "The police caught a person with 5kg of heroin.",
            "A truck was intercepted carrying poppy husk.",
            "Someone planted drugs in my car to frame me.",
            "Caught with drugs at airport security.",
            "Tried to smuggle brown sugar inside shoes on a flight.",
            "Airport police detained me for possessing party drugs.",
            "A courier parcel with narcotics was stopped at customs.",
            "My relative hid heroin in a suitcase before an international flight.",
        ],
    },
    {
        "key": "drug_consumption",
        "category": "Drug Trafficking",
        "law": (
            "Narcotic Drugs and Psychotropic Substances (NDPS) Act, 1985: Sections 27, 64A"
        ),
        "helpline": "112 / Local Police",
        "risk": "Medium",
        "position": (
            "Consuming a narcotic or psychotropic substance is an offence under NDPS Section 27, "
            "punishable with up to 1 year for the more serious listed drugs such as cocaine, morphine and "
            "heroin and up to 6 months for others, or a fine, or both. Under Section 64A, an addict who "
            "volunteers for medical treatment can get immunity from prosecution for small-quantity "
            "offences, so the law treats dependency differently from dealing."
        ),
        "outcome": (
            "Consumption cases usually involve small quantities, where treatment and counselling are real "
            "alternatives to a prison sentence."
        ),
        "steps": [
            "If you or someone you know is dependent, approach a government de-addiction centre; volunteering for treatment can give immunity under Section 64A",
            "If arrested for consumption, ask for a lawyer and for a medical test, because consumption is treated differently from possession or sale",
            "Do not carry parcels or bags for other people",
        ],
        "situations": [
            "What is the punishment for consuming illegal drugs?",
            "My brother was caught smoking ganja in a park.",
            "Police arrested my friend after a urine test showed cocaine.",
        ],
    },
    {
        "key": "kidnap",
        "category": "Kidnapping/Abduction",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 87, 137, 138, 140, 142, 143"
        ),
        "helpline": "100 / 112 (Police)",
        "risk": "High",
        "position": (
            "Taking or enticing a minor, or a person of unsound mind, out of lawful guardianship is "
            "kidnapping (BNS Section 137, up to 7 years and a fine), and compelling or deceiving a person "
            "to go from one place to another is abduction (Section 138). Kidnapping or abducting a person "
            "in order to murder is punished by Section 140(1) (life imprisonment, or up to 10 years, and "
            "a fine), and kidnapping for ransom by Section 140(2) (death or life imprisonment and a "
            "fine). Kidnapping or abducting a woman to compel her marriage or to force her into sexual "
            "intercourse is punished under Section 87 (up to 10 years and a fine). Wrongfully concealing "
            "or confining a kidnapped person is Section 142, and trafficking is covered by Section 143. "
            "These are cognizable offences."
        ),
        "outcome": (
            "Speed is critical: a fast FIR, location details and phone records are what allow the police "
            "to trace the person and the kidnappers."
        ),
        "steps": [
            "Call 112 or 100 at once and give the person's description, the last known location and any vehicle number",
            "Register an FIR; the police cannot ask you to wait",
            "If there is a ransom call, do not negotiate or pay on your own; note the number, time and what was said, and hand it to the police",
            "Share recent photographs, phone details and the names of anyone who may know something",
        ],
        "situations": [
            "Someone stole my wife and is demanding ransom",
            "My wife was taken away forcefully by strangers",
            "A man abducted a woman from the street",
            "My sister was taken away by unknown persons",
            "Someone kidnapped my husband for money",
            "A woman was abducted and forced into marriage",
            "A gang kidnapped a businessman for ransom",
            "A man dragged a girl into a van near the bus stop and drove away.",
        ],
    },
    {
        "key": "missing",
        "category": "Kidnapping/Abduction",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 137, 140, 143; Supreme Court directions on "
            "missing children"
        ),
        "helpline": "112 / 1098 (Childline)",
        "risk": "High",
        "position": (
            "There is no waiting period for reporting a missing person. Under the Supreme Court's "
            "directions in Bachpan Bachao Andolan v. Union of India (2013), every complaint of a missing "
            "child must be registered as an FIR immediately and the search must begin at once. If the "
            "child was taken by someone, BNS Sections 137 and 140 apply, and if a child is found "
            "trafficked or forced to beg, Sections 139 and 143 also apply. A missing adult can also be "
            "reported at any police station, and the police must act if the person may be in danger."
        ),
        "outcome": (
            "The first hours matter most; a recent photograph, clothing, last location and phone records "
            "help the police alert nearby stations and railway or bus stands."
        ),
        "steps": [
            "Go to the nearest police station or call 112 right away and ask for an FIR to be registered; do not accept a 24-hour waiting period",
            "For a child, also call Childline 1098",
            "Give a recent photograph, clothing, last known location and details of any phone or friends",
            "Keep checking with the investigating officer and ask for the FIR number",
        ],
        "situations": [
            "My child was kidnapped from school",
            "My daughter has been missing since yesterday",
            "My neighbor's child was taken by strangers",
            "My 15-year-old son did not come home from tuition and his phone is switched off.",
        ],
    },
    {
        "key": "arms",
        "category": "Arms Act Offenses",
        "law": (
            "Arms Act, 1959 (as amended in 2019): Sections 3, 25, 27, 30"
        ),
        "helpline": "100 / 112 (Police)",
        "risk": "High",
        "position": (
            "Acquiring, possessing or carrying a firearm or ammunition without a licence violates Section "
            "3. Under Section 25 as amended in 2019, unlicensed possession of an ordinary firearm carries "
            "2 to 5 years and a fine (Section 25(1B)), possessing prohibited arms or ammunition carries 7 "
            "to 14 years (Section 25(1A)), and illegal manufacture, sale, repair or conversion carries 7 "
            "years to life (Section 25(1)); for some of these offences the court can go below the "
            "minimum only for adequate and special reasons recorded in writing. Rash or celebratory firing that endangers life is "
            "punishable with up to 2 years or a fine up to ₹1 lakh (Section 25(9)). Using a firearm "
            "unlawfully is punished under Section 27 (at least 3 years and up to 7 years, 7 years to "
            "life for prohibited arms, and life imprisonment or death if the use causes death), and "
            "breaching the "
            "conditions of a licence is an offence under Section 30."
        ),
        "outcome": (
            "Arms cases are treated seriously and bail is decided by the court; whether the weapon is a "
            "prohibited arm and whether it was used decide the sentence range."
        ),
        "steps": [
            "If you are arrested, ask for the grounds of arrest in writing and call a criminal lawyer or legal aid (15100) at once",
            "Do not sign blank papers or a seizure memo you have not read",
            "If you hold a licence, check that it is valid for the weapon and area; carrying beyond its terms is also an offence",
            "To report someone threatening others with a weapon, call 112",
        ],
        "situations": [
            "I was caught carrying a pistol without licence in Delhi",
            "Police found an illegal gun in my house",
            "A person was found with unlicensed weapons",
            "Someone fired a gun in a crowded market",
            "I was arrested for carrying a country-made pistol",
            "Police seized an illegal rifle from my vehicle",
            "A man threatened people with an unlicensed firearm",
            "I have a gun at home but no licence for it",
            "Customs found a hidden weapon in my luggage",
            "A person was caught with prohibited arms",
            "Guests fired a gun into the air at a wedding and a child was hurt.",
        ],
    },
    {
        "key": "mv_accident",
        "category": "Motor Vehicles Act Violations",
        "law": (
            "Motor Vehicles Act, 1988: Sections 134, 134A, 161, 166, 184, 185; Bharatiya Nyaya Sanhita "
            "(BNS), 2023: Sections 106(1), 125, 281"
        ),
        "helpline": "112 / 100 (Police) / 108 (Ambulance)",
        "risk": "High",
        "position": (
            "After any accident the driver must take the injured person to the nearest hospital and "
            "report to the police (Motor Vehicles Act, Section 134), and a bystander who helps is "
            "protected from liability (Section 134A). Causing death by a rash or negligent act is BNS "
            "Section 106(1) (up to 5 years and a fine), endangering life or causing hurt by a rash or "
            "negligent act is Section 125, and rash driving on a public way is Section 281. Dangerous "
            "driving is an offence under Section 184 of the Motor Vehicles Act (6 months to 1 year, or a "
            "fine of ₹1,000 to ₹5,000, or both for a first offence) and drunk driving under Section 185 "
            "(up to 6 months, or a fine of ₹10,000, or both for a first offence). Injured people and "
            "families can claim compensation from the Motor Accident Claims Tribunal (Section 166), and "
            "victims of untraced hit-and-run vehicles can claim a fixed sum under the Compensation to "
            "Victims of Hit and Run Motor Accidents Scheme, 2022 (Section 161): ₹2 lakh for death and "
            "₹50,000 for grievous hurt."
        ),
        "outcome": (
            "Injury or death cases lead to a criminal case against the driver and a separate compensation "
            "claim; drunk driving and fleeing the scene weigh heavily against the driver."
        ),
        "steps": [
            "Stop, call 112 and 108, and take any injured person to the nearest hospital",
            "Report to the police and share your details; the police will register a case and an MLC",
            "Photograph vehicle positions and note the other vehicle's number before moving anything",
            "Inform your insurer promptly; compensation claims go to the Motor Accident Claims Tribunal",
        ],
        "situations": [
            "I hit a person with my bike and he got injured",
            "I was in an accident and someone got hurt badly",
            "I knocked down a pedestrian while driving fast",
            "Police stopped me for dangerous driving on highway",
            "My car hit another vehicle and the driver is injured",
            "I was driving drunk and hit a person",
            "A speeding car hit a cyclist at a signal and the driver drove away.",
        ],
    },
    {
        "key": "mv_violation",
        "category": "Motor Vehicles Act Violations",
        "law": (
            "Motor Vehicles Act, 1988: Sections 52, 122, 127, 194, 206, 207"
        ),
        "helpline": "112 / 100 (Police)",
        "risk": "Low",
        "position": (
            "Altering a vehicle without approval breaches Section 52. Parking or leaving a vehicle where "
            "it obstructs traffic or is dangerous breaches Section 122, and the police can tow it under "
            "Section 127 and the state's traffic rules, with a fine and towing and storage charges "
            "payable. Overloading is penalised under Section 194 (a fine plus a charge for each extra "
            "tonne), and the excess load can be unloaded on the spot. Police can inspect and impound your "
            "driving licence, registration certificate or insurance papers (Section 206) and detain a "
            "vehicle used without a valid registration, permit or tax (Section 207). You can pay a "
            "challan online through the state e-challan service or contest it in the traffic court or a "
            "Lok Adalat."
        ),
        "outcome": (
            "These are usually resolved by paying a fine and charges; contesting is possible if the "
            "challan cites the wrong section, date or vehicle."
        ),
        "steps": [
            "Check the challan or seizure memo for the section cited, the date and the officer's details",
            "Pay or contest through the e-challan portal, the traffic court or a Lok Adalat",
            "To get back a towed or detained vehicle, take the RC, licence, insurance and the receipt to the traffic police station or pound",
            "Ask for a receipt for any money paid and never pay cash without one",
        ],
        "situations": [
            "My car was impounded for wrong parking",
            "Police seized my vehicle for parking in no-parking zone",
            "My vehicle was towed away by traffic police",
            "Traffic police impounded my truck for overloading",
            "Traffic police fined me for riding without a helmet and kept my licence.",
        ],
    },
    {
        "key": "recovery_violence",
        "category": "Moneylender Harassment",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 308, 351, 127, 115, 117; RBI recovery "
            "guidelines"
        ),
        "helpline": "112 / Local Police",
        "risk": "High",
        "position": (
            "Using force or threats to recover money is a crime whatever the debt: extortion (BNS Section "
            "308, up to 7 years for simple extortion and more where the threat is of death or grievous "
            "hurt), criminal intimidation (Section 351), hurt (Sections 115 and 117) and wrongful "
            "confinement (Section 127). A moneylender cannot take your house or other property without a "
            "court decree. For regulated lenders such as banks and NBFCs, RBI rules bar harassment of "
            "borrowers and calls at odd hours, and you can complain to the lender's grievance officer and "
            "then to the RBI through cms.rbi.org.in."
        ),
        "outcome": (
            "Violence and threats give you a criminal complaint even if you really owe the money; the "
            "debt itself can only be recovered through a civil court."
        ),
        "steps": [
            "Do not hand over property or sign blank cheques or papers",
            "Record calls and keep messages and any injury reports as evidence",
            "File a police complaint for the threats or violence and approach the District Collector or Magistrate if the lender is unlicensed",
            "If the lender is a bank or NBFC, complain to its grievance officer and then to the RBI",
        ],
        "situations": [
            "A local moneylender is threatening to take my house for a small loan.",
            "The recovery agents are beating me up for missing an EMI.",
            "Someone used force to recover a debt from my father.",
            "A private lender's men came to my shop and locked me inside until I promised to pay.",
        ],
    },
    {
        "key": "usury_apps",
        "category": "Moneylender Harassment",
        "law": (
            "State Money Lenders Acts (for example the Tamil Nadu Prohibition of Charging Exorbitant "
            "Interest Act, 2003); BNS Sections 308, 351; IT Act, 2000: Sections 66C, 66D"
        ),
        "helpline": "1930 (Cybercrime) / Local Police",
        "risk": "Medium",
        "position": (
            "Charging exorbitant interest or lending without a licence breaches state moneylending laws, "
            "such as Tamil Nadu's Prohibition of Charging Exorbitant Interest Act, 2003 and the state "
            "Money Lenders Acts, and the local police and District Collector can act against it. "
            "Instant-loan apps that are not run by an RBI-regulated lender are unlawful, and threats, "
            "abusive calls or blackmail using your contacts or morphed photographs are crimes (BNS "
            "Sections 308 and 351, and IT Act Sections 66C and 66D). Report them at cybercrime.gov.in or "
            "on 1930, and complain to the RBI through cms.rbi.org.in."
        ),
        "outcome": (
            "Illegal lenders rely on fear; reporting early and refusing further payments under pressure "
            "usually ends the harassment, while genuine regulated loans still have to be repaid."
        ),
        "steps": [
            "Stop paying under threat, uninstall the app and revoke its access to contacts, camera and storage",
            "Screenshot the app name, phone numbers, messages and payment details",
            "Report at cybercrime.gov.in or on 1930 and to your local police",
            "Check on the RBI website that a lender is a regulated entity before you borrow",
        ],
        "situations": [
            "Moneylender is charging 10% interest per month unlawfully.",
            "I am being harassed by an illegal loan app.",
            "A loan app is sending my contact list abusive messages about my unpaid dues.",
        ],
    },
    {
        "key": "dv",
        "category": "Domestic Violence",
        "law": (
            "Protection of Women from Domestic Violence Act, 2005: Sections 12, 17, 18, 19, 20; Bharatiya "
            "Nyaya Sanhita (BNS), 2023: Sections 80, 85, 86; Dowry Prohibition Act, 1961"
        ),
        "helpline": "112 / 181 / 1091 (Women Helpline)",
        "risk": "High",
        "position": (
            "Cruelty by a husband or his relatives, including physical harm, mental harassment or "
            "harassment for dowry, is an offence under BNS Section 85 (up to 3 years and a fine; Section "
            "86 defines cruelty), and the death of a woman within 7 years of marriage in suspicious "
            "circumstances after dowry harassment is dowry death (Section 80). Giving or taking dowry is "
            "also punishable under the Dowry Prohibition Act, 1961. Separately, the Domestic Violence "
            "Act, 2005 lets a woman in a domestic relationship ask a Magistrate for a protection order "
            "(Section 18), the right to stay in the shared household (Sections 17 and 19), monetary "
            "relief (Section 20), custody of children and compensation, without filing a criminal case. "
            "You can apply directly or through a Protection Officer or service provider."
        ),
        "outcome": (
            "A protection order can be passed quickly, while a criminal case for cruelty or dowry takes "
            "longer; medical records, messages and witnesses strengthen both."
        ),
        "steps": [
            "If you are in danger, call 112, 181 or 1091 and go to a safe place; you cannot be thrown out of the shared household except by due process of law",
            "Photograph injuries and keep medical records, messages and a list of dowry items and gifts",
            "Contact a Protection Officer, a service provider or a One Stop Centre in your district, or apply to the Magistrate directly under the DV Act",
            "File an FIR for cruelty under BNS Section 85 if you want criminal action, and use free legal aid through the District Legal Services Authority",
        ],
        "situations": [
            "My husband and in-laws beat me for more dowry.",
            "I am being mentally harassed and locked in a room by my spouse.",
            "A woman is facing physical violence every day at home.",
            "How can I get a protection order against my abusive brother?",
            "My husband takes my salary and beats me when I ask for it back.",
        ],
    },
    {
        "key": "forced_marriage",
        "category": "Domestic Violence",
        "law": (
            "Prohibition of Child Marriage Act, 2006: Sections 9, 10, 11; Bharatiya Nyaya Sanhita (BNS), "
            "2023: Sections 87, 127, 351"
        ),
        "helpline": "1098 (Childline) / 112",
        "risk": "High",
        "position": (
            "A girl under 18 or a boy under 21 cannot lawfully marry, and arranging, performing or "
            "permitting a child marriage is punishable under the Prohibition of Child Marriage Act, 2006 "
            "(Sections 9 to 11); anyone can report it. For an adult, nobody can force a marriage: using "
            "threats is criminal intimidation (BNS Section 351), confining a person is wrongful "
            "confinement (Section 127), and taking a woman away to compel her marriage is covered by "
            "Section 87. A District Magistrate, who is the Child Marriage Prohibition Officer in many "
            "districts, can stop a child marriage."
        ),
        "outcome": (
            "Authorities can stop a planned child marriage before it happens, and adults who are confined "
            "can seek urgent protection from the police or the High Court."
        ),
        "steps": [
            "If you are under 18, call Childline 1098 or 112; anyone can report a planned child marriage",
            "Tell a teacher, school counsellor or other trusted adult, who can report it for you",
            "Keep your identity and age documents safe",
            "If you are an adult and are being confined, approach the police or the High Court for protection",
        ],
        "situations": [
            "My parents are forcing me into an early marriage against my will.",
            "My family is arranging my 16-year-old sister's wedding next month.",
        ],
    },
    {
        "key": "child_abuse_family",
        "category": "Domestic Violence",
        "law": (
            "Juvenile Justice (Care and Protection of Children) Act, 2015: Section 75; DV Act, 2005; "
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 115, 117; POCSO Act, 2012 if the abuse is "
            "sexual"
        ),
        "helpline": "1098 (Childline) / 112 / 181",
        "risk": "High",
        "position": (
            "Assaulting, abusing, neglecting or exposing a child in a way that causes the child "
            "unnecessary physical or mental suffering is cruelty to a child under Section 75 of the "
            "Juvenile Justice Act, 2015 (up to 3 years, or a fine of up to ₹1 lakh, or both), and it "
            "applies to anyone who has charge or control of the child. Physical injury also attracts BNS "
            "Sections 115 and 117. If the abuse is sexual, the POCSO Act applies and anyone who knows "
            "must report it. A mother can seek a protection order and a residence order for herself and "
            "her children under the Domestic Violence Act, 2005, and the Child Welfare Committee can take "
            "a child into protective custody."
        ),
        "outcome": (
            "Child protection authorities can act independently of any family dispute, and a protection "
            "order can move the child to safety while the case proceeds."
        ),
        "steps": [
            "Call Childline 1098 or 112 if the child is in immediate danger",
            "Get any injuries examined and keep the medical records and photographs",
            "Apply to the Magistrate for a protection and residence order under the DV Act, or approach the Child Welfare Committee",
            "If the abuse is sexual, file a POCSO complaint and use free legal aid (15100)",
        ],
        "situations": [
            "My father-in-law physically abused my children.",
            "My mother-in-law is torturing me and my kids.",
            "My in-laws are abusing my children emotionally.",
            "A family member physically hurt my kids.",
            "My relative is abusing my children at home.",
        ],
    },
    {
        "key": "cyber_fraud",
        "category": "Cybercrime",
        "law": (
            "Information Technology Act, 2000: Sections 66C, 66D; Bharatiya Nyaya Sanhita (BNS), 2023: "
            "Sections 318(4), 319"
        ),
        "helpline": "1930 (Cybercrime Portal) / 112",
        "risk": "High",
        "position": (
            "Cheating through a phone or computer by pretending to be someone else, such as a bank, a "
            "company or a relative, is punished under IT Act Section 66D (up to 3 years and a fine of up "
            "to ₹1 lakh), together with BNS Section 318(4) (cheating, up to 7 years) and Section 319 "
            "(cheating by personation). Using someone's password or identity is Section 66C. Speed "
            "matters: report on 1930 or at cybercrime.gov.in at once so the bank can try to freeze the "
            "money. Under RBI rules, if you report an unauthorised electronic transaction within 3 "
            "working days and the fraud was not caused by your own negligence, such as sharing an OTP, "
            "your liability can be zero. If you report after 3 but within 7 working days, your liability "
            "is capped at ₹5,000 to ₹25,000 depending on the type of account, and after 7 days it depends "
            "on the bank's board-approved policy."
        ),
        "outcome": (
            "Money can often be frozen only in the first hours after the transfer, so the report to 1930 "
            "and to your bank matters more than the later FIR."
        ),
        "steps": [
            "Call 1930 or report at cybercrime.gov.in at once and tell your bank to block the account or card",
            "Report the unauthorised transaction to your bank in writing within 3 working days (liability is capped if you report within 7) and ask for a complaint number",
            "Keep screenshots, the caller's number, transaction IDs and the website address",
            "File an FIR at the nearest police station or cyber police station and follow up with the bank",
        ],
        "situations": [
            "I lost money to an OTP scam on WhatsApp.",
            "I lost money through a UPI fraud call.",
            "Someone called and scammed me with a fake bank alert.",
            "I received a fraud call asking for OTP and lost money.",
            "A scammer took money from my account through phone fraud.",
            "I was victim of a UPI scam and lost 50000 rupees.",
            "Someone stole money online through payment fraud.",
            "I lost money to digital fraud on a fake website.",
            "A caller pretending to be from my bank asked me to install an app and my account was emptied.",
        ],
    },
    {
        "key": "cyber_abuse",
        "category": "Cybercrime",
        "law": (
            "Information Technology Act, 2000: Sections 43, 66, 66C, 66E, 67, 67A; Bharatiya Nyaya "
            "Sanhita (BNS), 2023: Sections 308, 351"
        ),
        "helpline": "1930 (Cybercrime Portal) / 112",
        "risk": "Medium",
        "position": (
            "Gaining unauthorised access to someone's account or computer, damaging or altering data, or "
            "deploying ransomware is punished under IT Act Sections 43 and 66 (up to 3 years, or a fine "
            "of up to ₹5 lakh, or both). Creating a fake profile or using another person's identity is "
            "Section 66C, and if it is used to cheat, Section 66D. Capturing or sharing private images "
            "without consent is Section 66E, and publishing obscene or sexually explicit material is "
            "Sections 67 and 67A. Demanding money under threat of leaking material is extortion (BNS "
            "Section 308) and criminal intimidation (Section 351). Organisations must report serious "
            "cyber incidents such as ransomware to CERT-In within 6 hours."
        ),
        "outcome": (
            "Platforms can remove content and lock accounts quickly if you report with evidence, while "
            "prosecution depends on tracing the account or IP address."
        ),
        "steps": [
            "Change your passwords, turn on two-factor authentication and sign out other devices",
            "Take screenshots of the profile, posts, messages and links before they are removed",
            "Report at cybercrime.gov.in or on 1930 and ask the platform to remove the content",
            "If someone is blackmailing you, do not pay; tell the police and keep the messages",
        ],
        "situations": [
            "My boyfriend is blackmailing with intimate videos.",
            "Someone hacked my Facebook account and is posting bad things.",
            "Someone is sharing my private photos online without consent.",
            "A person created a fake profile in my name.",
            "My company's database was encrypted by ransomware.",
            "Someone cloned my Instagram account and is asking my friends for money.",
        ],
    },
    {
        "key": "cheating",
        "category": "Fraud/Cheating",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 316, 318, 336, 338, 340"
        ),
        "helpline": "100 / 112 (Police)",
        "risk": "Medium",
        "position": (
            "Dishonestly inducing someone to hand over money or property by deceit is cheating (BNS "
            "Section 318), punished with up to 7 years and a fine where property is delivered (Section "
            "318(4)). Misusing money or property entrusted to you is criminal breach of trust (Section "
            "316(2), up to 5 years, or a fine, or both), which is punished more severely when the person "
            "entrusted is a public servant, banker, merchant or agent (Section 316(5)). Forged documents "
            "fall under Sections 336 to 340. A dispute can be both criminal and civil: you can file an "
            "FIR, and separately sue to recover the money. If the police call it a civil matter, you can "
            "write to the Superintendent of Police and then apply to a Magistrate (BNSS Sections 173(4) "
            "and 175(3))."
        ),
        "outcome": (
            "A written trail, such as agreements, receipts and bank transfers, decides whether the police "
            "and the court treat it as cheating, and the civil suit is the route to getting the money "
            "back."
        ),
        "steps": [
            "Collect agreements, receipts, bank statements and messages showing the promise and the payment",
            "Send a written demand to the other party by registered post or email",
            "File an FIR or a complaint before the Magistrate, with the police's economic offences wing for larger amounts",
            "Consider a civil suit for recovery in parallel",
        ],
        "situations": [
            "A builder took my money but did not give the flat.",
            "Someone sold me fake gold jewelry.",
            "My business partner ran away with company funds.",
            "A person misrepresented themselves to take a loan from me.",
            "My cousin borrowed money for a medical emergency with a forged hospital bill and never returned it.",
        ],
    },
    {
        "key": "investment_scam",
        "category": "Fraud/Cheating",
        "law": (
            "Banning of Unregulated Deposit Schemes (BUDS) Act, 2019; Bharatiya Nyaya Sanhita (BNS), "
            "2023: Section 318(4)"
        ),
        "helpline": "112 / Economic Offences Wing",
        "risk": "Medium",
        "position": (
            "Taking deposits and promising high or guaranteed returns without regulatory approval is "
            "prohibited by the Banning of Unregulated Deposit Schemes Act, 2019, which punishes the "
            "promoter, and it also amounts to cheating under BNS Section 318(4). Complaints can be made "
            "to the police economic offences wing, to SEBI through its SCORES portal for investment "
            "schemes, and to the RBI for deposit-taking. Check that an adviser or scheme is registered "
            "before investing."
        ),
        "outcome": (
            "Recovery depends on the scheme's attached assets; many victims filing together makes police "
            "action and attachment of the promoter's assets more likely."
        ),
        "steps": [
            "Collect receipts, agreements, advertisements, bank statements and messages from the scheme",
            "File a complaint with the economic offences wing or cyber police, preferably together with other investors",
            "Report to SEBI (SCORES) or the RBI depending on the type of scheme",
            "Stop sending money, including 'recovery fees' offered by strangers",
        ],
        "situations": [
            "Expectation of high returns from a Ponzi scheme led to loss.",
            "A company took deposits promising to double our money in a year and has now shut its office.",
        ],
    },
    {
        "key": "consumer_goods",
        "category": "Consumer Issues",
        "law": (
            "Consumer Protection Act, 2019: Sections 2(10), 2(11), 2(47), 35, 69; Consumer Protection "
            "(E-Commerce) Rules, 2020"
        ),
        "helpline": "1915 / 1800-11-4000 (National Consumer Helpline)",
        "risk": "Low",
        "position": (
            "You are a consumer when you buy goods or services for personal use. A defective product, a "
            "service that falls short, overcharging above the MRP or a misleading claim is a defect, a "
            "deficiency in service or an unfair trade practice under the Consumer Protection Act, 2019. "
            "Complaints go to the District Consumer Commission (for claims up to ₹50 lakh) through the "
            "e-Jagriti portal, which unified e-Daakhil and the other consumer portals from 1 January "
            "2025, within 2 years of the cause of action (Section 69). Relief can include repair, "
            "replacement, a refund, compensation and costs. Write to the seller first and try the "
            "National Consumer Helpline."
        ),
        "outcome": (
            "Most disputes settle after a written notice or a helpline call; a Commission can order a "
            "refund, compensation and costs."
        ),
        "steps": [
            "Gather the bill, warranty card, order confirmation and photos or videos of the defect",
            "Write to the seller or service centre and keep proof, then call the National Consumer Helpline 1915",
            "If unresolved, file on e-Jagriti within 2 years; there is no fee for claims up to ₹5 lakh",
            "For online orders also use the platform's grievance officer, who must acknowledge within 48 hours and resolve within a month",
        ],
        "situations": [
            "The laptop I bought has a manufacturing defect.",
            "The airline refused to refund my tickets for a cancelled flight.",
            "I was overcharged by a restaurant for bottled water.",
            "The online store sent me a stone instead of a phone.",
            "Service center is not repairing my AC under warranty.",
            "The medicine strip I bought from a chemist had expired a month earlier.",
            "A shop charged me above the MRP printed on the packet.",
        ],
    },
    {
        "key": "builder_delay",
        "category": "Consumer Issues",
        "law": (
            "Real Estate (Regulation and Development) Act, 2016: Sections 18, 31; Consumer Protection "
            "Act, 2019; BNS Sections 316, 318"
        ),
        "helpline": "1915 (National Consumer Helpline) / State RERA Authority",
        "risk": "Medium",
        "position": (
            "If a promoter fails to hand over a flat by the date in the agreement, RERA Section 18 lets "
            "you either withdraw and get a refund with interest, or stay in the project and get interest "
            "for every month of delay. File a complaint with your state's RERA Authority (Section 31), "
            "where the project must be RERA-registered, or approach the Consumer Commission; the Supreme "
            "Court held in Imperia Structures v. Anil Patni (2020) that the consumer remedy exists "
            "alongside RERA. If the builder took your money and abandoned the project, or sold the same "
            "flat twice, it can also be cheating and criminal breach of trust under BNS Sections 318 and "
            "316."
        ),
        "outcome": (
            "Refund with interest is the usual relief for a long delay; RERA registration, the "
            "agreement's possession date and your payment receipts decide the claim."
        ),
        "steps": [
            "Check the project's RERA registration number and the possession date in your builder-buyer agreement",
            "Send a written notice demanding possession or a refund with interest and keep the postal receipt",
            "File a complaint with the state RERA Authority or the Consumer Commission, choosing one forum for the same relief",
            "If money was taken and the project abandoned, also file a police complaint for cheating",
        ],
        "situations": [
            "Builder delayed my flat possession by 3 years",
            "Real estate developer has not given possession after 4 years",
            "Apartment builder took money but construction stopped",
            "My flat was supposed to be delivered 2 years ago but still pending",
            "Housing project delayed and builder is not responding",
            "Property developer asking for more money after missing deadline",
            "The builder did not transfer property ownership after full payment.",
            "The builder handed over property with defects and construction issues.",
        ],
    },
    {
        "key": "insurance",
        "category": "Consumer Issues",
        "law": (
            "Insurance Ombudsman Rules, 2017; IRDAI (Protection of Policyholders' Interests) Regulations; "
            "Consumer Protection Act, 2019"
        ),
        "helpline": "1915 (National Consumer Helpline) / IRDAI Bima Bharosa",
        "risk": "Low",
        "position": (
            "An insurer must settle or reject a claim in writing with reasons. If your claim is rejected "
            "or delayed, first write to the insurer's grievance officer. If it is not resolved within one "
            "month, you can approach the Insurance Ombudsman for your region (free of charge, for claims "
            "up to ₹30 lakh, within one year of the insurer's reply), use IRDAI's Bima Bharosa grievance "
            "portal, or file a complaint under the Consumer Protection Act, 2019. Ask for the exact "
            "policy clause the insurer relied on."
        ),
        "outcome": (
            "The Ombudsman route is free and quick and many rejections are reversed on review; the policy "
            "wording and the insurer's written reasons decide the case."
        ),
        "steps": [
            "Request the rejection letter and the policy clause the insurer relied on, in writing",
            "Complain to the insurer's grievance officer and keep the acknowledgement",
            "If unresolved within one month, approach the Insurance Ombudsman for your region or use IRDAI Bima Bharosa",
            "The Consumer Commission remains available if the Ombudsman route does not work",
        ],
        "situations": [
            "The insurer rejected my health insurance claim saying my condition was pre-existing.",
            "My car insurance claim was denied after the accident.",
            "My insurance company has not settled my claim for four months.",
        ],
    },
    {
        "key": "encroachment",
        "category": "Property Disputes",
        "law": (
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 324, 329; Specific Relief Act, 1963: Section "
            "6; Limitation Act, 1963"
        ),
        "helpline": "112 / 100 (Police) / 15100 (Legal Aid)",
        "risk": "Medium",
        "position": (
            "Entering someone's property to intimidate, insult or commit an offence is criminal trespass "
            "(BNS Section 329(1)), punished by Section 329(3) with up to 3 months, or a fine of up to "
            "₹5,000, or both; entering a house or building carries up to 1 year, or a fine of up to "
            "₹5,000, or both (Section 329(4)). Damaging crops, trees or a boundary wall is mischief "
            "(Section 324). Disputes over ownership, boundaries or a passage are civil matters: you can "
            "sue for a declaration, an injunction or possession, and under Section 6 of the Specific "
            "Relief Act, 1963 a person dispossessed without due process of law can sue within 6 months to "
            "recover possession without proving title. A suit to recover possession generally has a "
            "12-year limit (Limitation Act, 1963), so act early."
        ),
        "outcome": (
            "Boundary and encroachment disputes are decided in civil court on documents and survey "
            "evidence; trespass or damage adds a criminal complaint but not a quick remedy."
        ),
        "steps": [
            "Photograph the encroachment or damage with dates and gather your title deed, survey map, tax receipts and encumbrance certificate",
            "Have the revenue or municipal surveyor measure the boundary and ask for a written report",
            "Send a legal notice through a lawyer and file a police complaint for trespass or damage",
            "File a civil suit for an injunction or possession; mediation is often quicker between neighbours",
        ],
        "situations": [
            "My neighbor is encroaching on my land and building a wall.",
            "My neighbor demolished the boundary wall of my plot.",
            "A person trespassed into my farmland and destroyed crops.",
            "Someone built a structure on my vacant plot without permission.",
            "My neighbor diverted the water pipeline crossing my land.",
            "Someone illegally cut trees from my property.",
            "My neighbor blocked the common pathway to my house.",
            "Someone occupied my shop during my absence and won't leave.",
            "A person is using my land for parking without permission.",
            "My property boundaries are being disputed by neighbor.",
            "My neighbour has built a staircase that extends two feet onto my land.",
        ],
    },
    {
        "key": "tenancy",
        "category": "Property Disputes",
        "law": (
            "Transfer of Property Act, 1882: Sections 105, 106, 108; state Rent Control Acts; Model "
            "Tenancy Act, 2021 (where adopted)"
        ),
        "helpline": "112 / 15100 (Legal Aid)",
        "risk": "Low",
        "position": (
            "A lease is governed by the Transfer of Property Act, 1882, which defines a lease (Section "
            "105), requires 15 days' notice to end a month-to-month tenancy (Section 106) and sets out "
            "the rights of landlord and tenant (Section 108). Many states have Rent Control Acts that "
            "override these rules and allow eviction only on specified grounds through the Rent "
            "Controller, and the Model Tenancy Act, 2021 applies where a state has adopted it (it caps a "
            "residential security deposit at 2 months' rent and requires 24 hours' written notice before "
            "the landlord enters). Whichever law applies, a landlord cannot lock you out or cut services, "
            "and a tenant who stays on after the lease ends can be removed only through the Rent "
            "Authority or the civil court. A deposit that is wrongly withheld can be recovered by legal "
            "notice and then a suit."
        ),
        "outcome": (
            "Most tenancy disputes are about deposits and notice periods and are settled after a legal "
            "notice; eviction needs the Rent Controller or a court order."
        ),
        "steps": [
            "Read the rent agreement for the notice period, deposit and lock-in terms and check your state's Rent Control Act",
            "Send a written notice by registered post or email with the facts and a deadline",
            "Do not change locks, cut electricity or remove belongings yourself",
            "If unresolved, approach the Rent Controller or Rent Authority, or file a civil suit for money recovery or eviction",
        ],
        "situations": [
            "The landlord refused to return my security deposit after I vacated.",
            "My tenant is not vacating the house even after notice period.",
            "My landlord entered my rented flat without permission.",
            "My tenant changed the locks and is not giving me access.",
            "The landlord is harassing me to vacate before lease expiry.",
            "The tenant sublet my property without my consent.",
            "The landlord is demanding illegal charges beyond rent agreement.",
            "The tenant caused major damage to my property and refuses to pay.",
            "My landlord changed the locks while I was away for a weekend.",
        ],
    },
    {
        "key": "title_forgery",
        "category": "Property Disputes",
        "law": (
            "Transfer of Property Act, 1882: Section 54; Registration Act, 1908: Sections 17, 49; Hindu "
            "Succession Act, 1956 (as amended in 2005); Bharatiya Nyaya Sanhita (BNS), 2023: Sections "
            "336, 338, 340"
        ),
        "helpline": "112 / 15100 (Legal Aid)",
        "risk": "Medium",
        "position": (
            "A sale of immovable property worth ₹100 or more is valid only if made by a registered deed "
            "(Transfer of Property Act, Section 54, and Registration Act, Section 17). A forged deed or "
            "forged signature is a crime (BNS Sections 336, 338 and 340), and a sale based on it can be "
            "set aside by a civil court, so file both a police complaint and a suit for declaration and "
            "cancellation of the sale deed. Hindu daughters have equal rights in ancestral property "
            "(Hindu Succession Act, 1956, as amended in 2005), and a co-owner or family member cannot "
            "sell your share. Partition suits decide shares, and a court can attach property for someone "
            "else's debt only to the extent of that person's interest."
        ),
        "outcome": (
            "Title disputes turn on registered documents and revenue records; a prompt injunction can "
            "freeze a sale while the court decides."
        ),
        "steps": [
            "Get certified copies of the sale deed, the encumbrance certificate and the revenue or mutation records from the Sub-Registrar and Tahsildar",
            "If forgery is suspected, file a police complaint and notify the Sub-Registrar in writing to stop further registration",
            "File a civil suit for declaration, partition or cancellation, with an injunction to freeze any sale",
            "Keep every original document safe and consider mediation for family disputes",
        ],
        "situations": [
            "Someone forged my property documents and sold my land.",
            "A family member illegally occupied my ancestral property.",
            "Someone is claiming ownership of my inherited property.",
            "The previous owner is refusing to hand over property possession.",
            "My property papers were stolen and used to create fake sale deed.",
            "The co-owner is not allowing me to use my share of property.",
            "The society is not transferring flat ownership in my name.",
            "A person created fake documents showing ownership of my house.",
            "My business partner is claiming sole ownership of joint property.",
            "The seller took money but is not executing the sale deed.",
            "My family is forcing me to give up my property rights.",
            "My property was attached by court for someone else's debt.",
            "Someone forged my signature on property transfer documents.",
            "The housing society is not issuing NOC for property sale.",
            "My relative sold family property without consent of all members.",
            "My uncle sold our family house without telling me or my sister.",
        ],
    },
    {
        "key": "termination",
        "category": "Labour Law",
        "law": (
            "Industrial Relations Code, 2020; Code on Wages, 2019; Code on Social Security, 2020; "
            "Occupational Safety, Health and Working Conditions Code, 2020 (the four Labour Codes, in "
            "force from 21 November 2025)"
        ),
        "helpline": "Assistant Labour Commissioner (state) / 15100 (Legal Aid)",
        "risk": "Medium",
        "position": (
            "The Industrial Relations Code, 2020 replaced the Industrial Disputes Act, 1947. A worker "
            "generally cannot be retrenched without a month's notice or pay in lieu, compensation of 15 "
            "days' average pay for every completed year of service, and notice to the government. "
            "Establishments with 300 or more workers need government permission for lay-off, retrenchment "
            "or closure (the earlier threshold was 100). Employers must also deposit 15 days' wages for "
            "each retrenched worker into a re-skilling fund, which is transferred to the worker within 45 "
            "days, and dues must be settled within 2 working days of removal, retrenchment or "
            "resignation. Disputes go first to the grievance redressal committee, where the establishment "
            "has 20 or more workers, and then to conciliation or the Industrial Tribunal. These "
            "protections cover workers; managerial staff depend mainly on their contract. Central Rules "
            "were notified in May 2026, but state rules differ."
        ),
        "outcome": (
            "A dismissal without notice, compensation or a fair process can be challenged for "
            "reinstatement or compensation; the contract, wage records and the termination letter decide "
            "the claim."
        ),
        "steps": [
            "Ask for the termination letter and the reason in writing and do not sign a resignation or settlement under pressure",
            "Collect your appointment letter, payslips, bank statements and emails",
            "Send a written demand for dues and reinstatement and use the grievance committee if there is one",
            "Approach the state Labour Commissioner or Conciliation Officer, or the Industrial Tribunal, and use free legal aid if needed",
        ],
        "situations": [
            "My employer terminated me without notice or compensation.",
            "I was fired from job without any valid reason.",
            "I was removed from service after raising safety concerns.",
            "The company forced me to resign by creating hostile environment.",
            "I was terminated during medical leave for serious illness.",
            "I was suspended without inquiry or charges.",
            "I was laid off without proper retrenchment compensation.",
            "My employer terminated me after I complained about harassment.",
            "I was removed for joining a workers' union.",
            "My employer refuses to accept my resignation and release me.",
            "My company shut down our unit overnight and told all workers not to come back.",
        ],
    },
    {
        "key": "workplace_rights",
        "category": "Labour Law",
        "law": (
            "Sexual Harassment of Women at Workplace Act, 2013; Code on Wages, 2019: Section 3; "
            "Occupational Safety, Health and Working Conditions Code, 2020; Bharatiya Nyaya Sanhita "
            "(BNS), 2023: Section 75"
        ),
        "helpline": "112 / 181 / Assistant Labour Commissioner (state)",
        "risk": "Medium",
        "position": (
            "Sexual harassment at work is covered by the Sexual Harassment of Women at Workplace Act, "
            "2013: every employer with 10 or more employees must have an Internal Committee, and a "
            "complaint can be made within 3 months of the incident (which the committee can extend by 3 "
            "months). It is also an offence under BNS Section 75. The Code on Wages, 2019 bars gender "
            "discrimination in pay and recruitment (Section 3). An unsafe workplace or missing safety "
            "equipment breaches the Occupational Safety, Health and Working Conditions Code, 2020, and "
            "can be reported to the Inspector-cum-Facilitator; a worker injured at work can claim "
            "compensation under the Code on Social Security, 2020."
        ),
        "outcome": (
            "Written complaints and a record of dates and witnesses are what make these cases workable; "
            "retaliation after a complaint is a separate issue to raise early."
        ),
        "steps": [
            "Write down dates, places, witnesses and the exact words used and save emails and chats",
            "For sexual harassment, file a written complaint with the Internal Committee, or the Local Committee if the employer has fewer than 10 staff",
            "For unsafe conditions, report in writing to the employer and the Inspector-cum-Facilitator and keep photographs",
            "Get legal advice quickly if you are dismissed after complaining, because the complaint deadlines are short",
        ],
        "situations": [
            "My employer discriminated against me based on gender.",
            "The factory has no safety equipment for workers.",
            "I am being harassed at workplace by senior employees.",
            "My workplace has unsafe conditions leading to accidents.",
            "I was denied promotion despite meeting all criteria.",
            "My manager keeps making sexual remarks about me in front of the team.",
        ],
    },
    {
        "key": "wages_benefits",
        "category": "Labour Law",
        "law": (
            "Code on Wages, 2019; Code on Social Security, 2020; Occupational Safety, Health and Working "
            "Conditions Code, 2020"
        ),
        "helpline": "Assistant Labour Commissioner (state) / 15100 (Legal Aid)",
        "risk": "Medium",
        "position": (
            "The Code on Wages, 2019 requires monthly wages to be paid by the 7th day of the following "
            "month, bars unauthorised deductions and requires at least the minimum wage. Overtime is "
            "allowed only with the worker's consent and must be paid at twice the normal rate. Provident "
            "fund, ESI, gratuity and maternity benefit now come under the Code on Social Security, 2020: "
            "gratuity is generally payable after 5 years of service and after 1 year for fixed-term "
            "employees, and maternity benefit is 26 weeks for the first two children. Employers must give "
            "an appointment letter and wage slips. Claims for unpaid wages go to the Labour Commissioner "
            "or Inspector-cum-Facilitator, and PF and ESI complaints go to the EPFO and ESIC grievance "
            "portals."
        ),
        "outcome": (
            "Unpaid wage and benefit claims are usually recoverable with documents such as payslips, bank "
            "statements and the appointment letter; the labour authority can order payment."
        ),
        "steps": [
            "Gather your offer letter, payslips and bank statements and calculate what is unpaid",
            "Send a written demand to HR or the employer by email and registered post",
            "File a claim with the Labour Commissioner or Inspector-cum-Facilitator, and use the EPFO or ESIC grievance portals for PF or ESI problems",
            "Do not accept a partial settlement in exchange for a no-claim certificate without legal advice",
        ],
        "situations": [
            "The company has not paid my salary for 3 months.",
            "My employer is not depositing PF contributions.",
            "The factory owner made me work 14 hours daily without overtime pay.",
            "My company deducted salary without explanation.",
            "The employer is not providing appointment letter or payslips.",
            "I was denied maternity leave as per law.",
            "My wages are below minimum wage prescribed by government.",
            "My employer is not giving relieving letter after resignation.",
            "The contractor is not paying wages to construction workers.",
            "My employer refuses to pay gratuity after 10 years of service.",
            "The company is forcing unpaid overtime and weekend work.",
            "My employer is deducting excess amount from salary as penalty.",
            "The company changed my designation without consent and reduced salary.",
            "My employer is not providing ESI medical benefits.",
            "I was denied earned leave and casual leave.",
            "The contractor abandoned the project without paying workers.",
            "The company is forcing me to work on national holidays without extra pay.",
            "My salary is delayed every month by 20-30 days.",
            "The employer is not issuing experience certificate after resignation.",
            "The company reduced my salary without prior notice or agreement.",
        ],
    },
    {
        "key": "school_rights",
        "category": "Education & Student Rights",
        "law": (
            "Right of Children to Free and Compulsory Education (RTE) Act, 2009: Sections 16, 17; "
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 115, 117"
        ),
        "helpline": "1098 (Childline) / 112",
        "risk": "Medium",
        "position": (
            "The RTE Act, 2009 prohibits physical punishment and mental harassment of a child (Section "
            "17), and violating it attracts disciplinary action against the teacher. A child cannot be "
            "expelled from school until elementary education is completed (Section 16). Hitting a student "
            "that causes injury is also an offence under BNS Sections 115 and 117, which apply to "
            "teachers like anyone else. Complaints can go to the principal and school management, the "
            "District Education Officer and the State Commission for Protection of Child Rights, and for "
            "fee or certificate disputes in colleges, to the university and the UGC's student grievance "
            "system. If a school acts without a fair hearing, the High Court can be approached by writ."
        ),
        "outcome": (
            "Schools usually act once a written complaint reaches the management and the education "
            "department; serious injury also supports a criminal complaint."
        ),
        "steps": [
            "Write down what happened with the date, place and witnesses and get medical treatment and a report for any injury",
            "Complain in writing to the principal and management committee and to the District Education Officer, and call Childline 1098 for a child under 18",
            "For repeated or serious violence, file a police complaint",
            "For expulsion or fee disputes, appeal to the State Commission for Protection of Child Rights or the education department, and to the High Court by writ if needed",
        ],
        "situations": [
            "My teacher hit me with a ruler in class.",
            "My teacher slapped me in front of the entire class.",
            "A college principal rusticated me without a fair hearing.",
            "A school expelled a 12-year-old child because her parents protested against fee hike.",
            "My classmate was verbally abused and humiliated by staff for being from a minority group.",
            "A college is refusing to return my original certificates after I left the course.",
        ],
    },
    {
        "key": "ragging",
        "category": "Education & Student Rights",
        "law": (
            "UGC (Curbing the Menace of Ragging in Higher Educational Institutions) Regulations, 2009; "
            "Bharatiya Nyaya Sanhita (BNS), 2023: Sections 115, 117, 127, 351"
        ),
        "helpline": "1800-180-5522 (National Anti-Ragging Helpline, 24x7) / 112",
        "risk": "High",
        "position": (
            "Ragging, meaning any act that causes or is likely to cause physical or psychological harm or "
            "fear, or that forces a junior to do something against their will, is banned in all higher "
            "educational institutions by the UGC Regulations on Curbing the Menace of Ragging, 2009, and "
            "it is also a crime: BNS Sections 115 and 117 (hurt), 127 (wrongful confinement) and 351 "
            "(intimidation) can apply. Every institution must have an Anti-Ragging Committee and Squad, "
            "serious cases must be reported to the police, and punishments include suspension, expulsion "
            "and withholding of degrees. A student or parent can complain to the National Anti-Ragging "
            "Helpline on 1800-180-5522, by email to helpline@antiragging.in or at antiragging.in."
        ),
        "outcome": (
            "The helpline passes complaints to the institution and monitoring agency, and serious cases "
            "lead to suspension or expulsion and a police case."
        ),
        "steps": [
            "Call the National Anti-Ragging Helpline 1800-180-5522 (24x7) or email helpline@antiragging.in",
            "Write down names, dates and places and keep messages, photographs and medical reports",
            "Complain in writing to the Anti-Ragging Committee, the Principal and the warden",
            "For injury or confinement, file a police complaint; the institution must not discourage you",
        ],
        "situations": [
            "I was bullied and beaten up by a group of seniors.",
            "Seniors forced me to strip and do push-ups in the hostel at night.",
            "First-year students are being ragged by seniors and the warden is ignoring it.",
            "A group of seniors took our phones and made us sing and dance in the mess every night.",
        ],
    },
    {
        "key": "fir",
        "category": "Police & FIR Procedure",
        "law": (
            "Bharatiya Nagarik Suraksha Sanhita (BNSS), 2023: Sections 173, 175(3); Lalita Kumari v. "
            "Government of U.P. (2014)"
        ),
        "helpline": "112 / 100 (Police) / 15100 (Legal Aid)",
        "risk": "Low",
        "position": (
            "For a cognizable offence the police must register an FIR, and they cannot refuse because the "
            "incident happened in another area: any police station must record it as a Zero FIR and "
            "transfer it (BNSS Section 173(1)). You can report orally, in writing or electronically, and "
            "if you report electronically you must sign within 3 days. You are entitled to a free copy of "
            "the FIR. For offences punishable with 3 years or more but less than 7 years, the officer "
            "may, with a DSP's permission, hold a preliminary enquiry of up to 14 days before registering "
            "(Section 173(3)). If the station still refuses, send your complaint in writing to the "
            "Superintendent of Police (Section 173(4)); if the SP does not act, apply to a Magistrate, "
            "supported by an affidavit (Section 175(3)). Lalita Kumari v. Government of U.P. (2014) holds "
            "that registration is mandatory when the information discloses a cognizable offence."
        ),
        "outcome": (
            "Most refusals end once the complaint is in writing, acknowledged and escalated to the "
            "Superintendent of Police; the Magistrate route is the final remedy."
        ),
        "steps": [
            "Ask politely for an FIR to be registered, note the officer's name and the time and submit the complaint in writing for a stamped acknowledgement",
            "Try another police station (a Zero FIR) or your state police's e-FIR facility",
            "Post or email the complaint to the Superintendent or Commissioner of Police (BNSS Section 173(4))",
            "If there is still no action, apply to the Magistrate with an affidavit (BNSS Section 175(3)), with help from a lawyer or legal aid",
        ],
        "situations": [
            "The station house officer is not registering an FIR for my stolen bike and keeps asking me to come back tomorrow.",
            "The police told me it is a civil matter and refused to take my complaint about a forged document.",
            "I want to file a complaint but the incident happened in another city.",
            "Police refused to register my complaint.",
        ],
    },
    {
        "key": "arrest_bail",
        "category": "Police & FIR Procedure",
        "law": (
            "Bharatiya Nagarik Suraksha Sanhita (BNSS), 2023: Sections 35, 47, 58, 478, 480, 482; "
            "Constitution of India, Article 22"
        ),
        "helpline": "112 / 15100 (Legal Aid)",
        "risk": "Medium",
        "position": (
            "A person arrested must be told the grounds of arrest and that bail is a right in bailable "
            "offences (BNSS Section 47), and a friend or relative must be informed. For many offences the "
            "police must first issue a notice of appearance instead of arresting (Section 35). An "
            "arrested person must be produced before a Magistrate within 24 hours, excluding travel time "
            "(Section 58), and has the right to consult a lawyer of their choice (Article 22), with free "
            "legal aid if they cannot afford one. Bail in a bailable offence is a right (Section 478), "
            "bail in a non-bailable offence is decided by the court (Section 480), and a person who fears "
            "arrest can ask the court for anticipatory bail (Section 482)."
        ),
        "outcome": (
            "Bail depends on the seriousness of the offence and the risk of flight or tampering; being "
            "represented from the first hearing makes a real difference."
        ),
        "steps": [
            "Ask for the grounds of arrest and the arrest memo and make sure a relative or friend has been told",
            "Insist on being produced before a Magistrate within 24 hours",
            "Ask for a lawyer, or for free legal aid through 15100, before answering detailed questions",
            "Apply for bail, and if you fear being arrested ask a lawyer about anticipatory bail",
        ],
        "situations": [
            "I was arrested yesterday and I do not know my rights.",
            "The police called my brother to the station without telling us why and are holding him overnight.",
            "How can I apply for anticipatory bail?",
            "My son was arrested in a false case and we need to get him bail.",
        ],
    },
]


def render_output(g):
    steps = " ".join(f"{i}. {s}" for i, s in enumerate(g["steps"], 1))
    return (
        f"**Applicable Law + Section:** {g['law']}\n"
        f"**Legal Position:** {g['position']}\n"
        f"**Predicted Outcome:** {g['outcome']}\n"
        f"**Risk Level:** {g['risk']}\n"
        f"**Next Steps:** {steps}\n"
        f"**Helpline Numbers:** {g['helpline']}\n"
        f"**Disclaimer:** {DISCLAIMER}"
    )


def validate():
    seen = set()
    for g in GROUPS:
        if g["risk"] not in ("High", "Medium", "Low"):
            sys.exit(f"{g['key']}: risk must be High, Medium or Low")
        for s in g["steps"]:
            if re.search(r"\d+\.\s", s):
                sys.exit(f"{g['key']}: a next step contains 'digit. ' and would be split wrongly: {s}")
        for s in g["situations"]:
            key = (g["category"], s.lower().strip())
            if key in seen:
                sys.exit(f"duplicate situation in {g['category']}: {s}")
            seen.add(key)


def main():
    validate()
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    n = 0
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        for g in GROUPS:
            out = render_output(g)
            for situation in g["situations"]:
                f.write(json.dumps({
                    "instruction": situation,
                    "output": out,
                    "category": g["category"],
                    "statute": g["law"],
                    "group": g["key"],
                }, ensure_ascii=False) + "\n")
                n += 1
    cats = {g["category"] for g in GROUPS}
    print(f"Wrote {n} records ({len(GROUPS)} answer groups, {len(cats)} categories) to {os.path.normpath(OUTPUT_PATH)}")


if __name__ == "__main__":
    main()
