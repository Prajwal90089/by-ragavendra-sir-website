"""The nine development chapters: title, then one entry per fact with its photo (Kannada, English).
Sources: chapters 1, 2, 4-8 the Development Report (the two PM-USP pages in chapter 5: the user's video of the Ministry
of Education's answer to his Lok Sabha question No. 1034, 28.12.2026), sector-wise (BJP Lok Sabha 2024 flyers: campaign claims, not
checked against government records); chapter 9 the report's section 8 (government pages: proposals only, not linked
to the MP); chapter 3 the airport facts used in the earlier film. The Kadadakatte opening date is printed on the
banner in the user's photo of the opening (the page now shows the user's photo of the flyover). The bars each fact stays on screen are in beats.CH_ITEMS (same order).
big = (prefix, value, suffix, decimals[, counts up from])."""
CR = (" ಕೋಟಿ", " crore")
LAKH = (" ಲಕ್ಷ", " lakh")

CHAPTERS = [
    # 1 ------------------------------------------------------------------ infrastructure
    (("ಮೂಲಸೌಕರ್ಯ ಅಭಿವೃದ್ಧಿ", "Infra developments"), [
        dict(mode="dark", pic="n-sigandurbridge", kick=("ಮೇಲ್ಸೇತುವೆ, ಕೆಳಸೇತುವೆ ಮತ್ತು ಸೇತುವೆಗಳು", "Flyovers, underpasses and bridges"),
             big=("₹", 887.82, CR, 2), cap=("ಒಟ್ಟು ಸುಮಾರು", "about, in all")),
        dict(mode="light", pic="n-road", fx=.75, kick=("ರಸ್ತೆ ಸಹಿತ ಸೇತುವೆಗಳು", "Bridges built with roads"),
             big=("₹", 744.18, CR, 2), cap=("ರಸ್ತೆ ಕಾಮಗಾರಿಯೂ ಸೇರಿ", "including the road work"),
             lines=[("6 ಸೇತುವೆ, 567 ಕಿ.ಮೀ. ಗ್ರಾಮೀಣ ರಸ್ತೆ (ಪಿಎಂಜಿಎಸ್‌ವೈ)  ·  ₹375 ಕೋಟಿ", "6 bridges and 567 km of rural roads (PMGSY)  ·  ₹375 crore"),
                    ("ಬೆಕ್ಕೋಡಿ, ಹೊಸನಗರ ಸೇತುವೆಗಳು, ರಾ.ಹೆ. 766ಸಿ  ·  ₹313.56 ಕೋಟಿ", "Bekkodi and Hosanagara bridges, NH 766C  ·  ₹313.56 crore"),
                    ("ತೀರ್ಥಹಳ್ಳಿ ತುಂಗಾ ಸೇತುವೆ ಮತ್ತು ಬೈಪಾಸ್  ·  ₹55.62 ಕೋಟಿ", "Thirthahalli Tunga bridge and bypass  ·  ₹55.62 crore")]),
        dict(mode="dark", pic="n-sigandurbridge", kick=("ಶರಾವತಿ ಹಿನ್ನೀರು", "Sharavathi backwaters"),
             big=("", 2.25, (" ಕಿ.ಮೀ.", " km"), 2), cap=("ಸಿಗಂದೂರು ಕೇಬಲ್ ಸೇತುವೆ  ·  ₹423.15 ಕೋಟಿ", "Sigandur cable bridge  ·  ₹423.15 crore")),
        dict(mode="light", pic="n-robring", fx=1.0, fy=.5, kick=("ರೈಲ್ವೆ ಮೇಲ್ಸೇತುವೆಗಳು", "Railway overbridges"),
             big=("", 8, "", 0), cap=("ರೈಲ್ವೆ ಗೇಟ್‌ಗಳ ಮೇಲೆ ರಸ್ತೆ ಮೇಲ್ಸೇತುವೆಗಳು", "road overbridges at level crossings"),
             lines=[("ಸೋಮಿನಕೊಪ್ಪ, ಸವಳಂಗ, ಕಡದಕಟ್ಟೆ  ·  ₹116 ಕೋಟಿ", "Sominakoppa, Savalanga, Kadadakatte  ·  ₹116 crore"),
                    ("ಹೊಸೂರು ಮತ್ತು ತಾಳಗುಪ್ಪ  ·  ₹198.38 ಕೋಟಿ", "Hosur and Talaguppa  ·  ₹198.38 crore"),
                    ("ವಿದ್ಯಾನಗರ, ರಾ.ಹೆ. 13  ·  ₹43.96 ಕೋಟಿ", "Vidyanagar, NH 13  ·  ₹43.96 crore"),
                    ("ಸಾಗರ–ಸೊರಬ ರಸ್ತೆ ₹25 ಕೋಟಿ  ·  ಅರಸಾಳು ₹2.17 ಕೋಟಿ", "Sagara–Soraba road ₹25 crore  ·  Arasalu ₹2.17 crore")]),
        dict(mode="dark", pic="n-kadadakatte", side="bottom", fy=.85, pan=0, kick=("ಭದ್ರಾವತಿ", "Bhadravathi"),
             title=("ಕಡದಕಟ್ಟೆ ರೈಲ್ವೆ ಮೇಲ್ಸೇತುವೆ", "Kadadakatte railway overbridge"),
             cap=("ಲೋಕಾರ್ಪಣೆ  ·  26 ಏಪ್ರಿಲ್ 2025", "Opened  ·  26 April 2025")),
        dict(mode="light", pic="n-robring", fx=.3, fy=.5, kick=("ಕೆಳಸೇತುವೆಗಳು", "Underpasses"),
             big=("", 20, "+", 0), cap=("ರೈಲ್ವೆ ಕೆಳಸೇತುವೆಗಳು, ಶಿವಮೊಗ್ಗ–ತಾಳಗುಪ್ಪ  ·  ₹9.42 ಕೋಟಿ", "rail underbridges, Shivamogga–Talaguppa  ·  ₹9.42 crore"),
             lines=[("ಮಲ್ಲೇಶ್ವರ ನಗರ ಕೆಳಸೇತುವೆ  ·  ₹6 ಕೋಟಿ", "Malleshwara Nagar underpass  ·  ₹6 crore"),
                    ("ಪಿ ಅಂಡ್ ಟಿ ಕಾಲೋನಿ ಕೆಳಸೇತುವೆ  ·  ₹3.65 ಕೋಟಿ", "P&T Colony underpass  ·  ₹3.65 crore"),
                    ("ಶಿವಮೊಗ್ಗ ನಿಲ್ದಾಣ: ಎರಡನೇ ಪಾದಚಾರಿ ಸೇತುವೆ, ಲಿಫ್ಟ್  ·  ₹1 ಕೋಟಿ", "Shivamogga station: second footbridge and lift  ·  ₹1 crore")]),
    ]),
    # 2 ------------------------------------------------------------------ railways
    (("ರೈಲ್ವೆ ಅಭಿವೃದ್ಧಿ", "Railway development"), [
        dict(mode="dark", pic="n-trainhills", kick=("ರೈಲು ಸೇವೆಗಳು", "Train services"),
             big=("", 28, (" ರೈಲುಗಳು ಪ್ರತಿ ವಾರ", " trains per week"), 0, 8), cap=("2009ಕ್ಕೂ ಮೊದಲು ಕೇವಲ 8–10", "against only 8–10 before 2009"),
             lines=[("ರೈಲ್ವೆ ಕಾಮಗಾರಿಗಳು: ಒಟ್ಟು ಸುಮಾರು ₹1,687.85 ಕೋಟಿ", "Railway works: about ₹1,687.85 crore in all")],
             panel=("rails", dict(head=("ಶಿವಮೊಗ್ಗದಲ್ಲಿ ವಾರಕ್ಕೆ ರೈಲುಗಳು", "Trains per week at Shivamogga"), vmax=28,
                                  rows=[dict(label=("2009ಕ್ಕೂ ಮೊದಲು", "Before 2009"), v=(8, 10), t=1.1, d=.9),
                                        dict(label=("ಇಂದು", "Today"), v=28, t=1.8, d=2.0, hl=True)]))),
        dict(mode="light", pic="n-railflyover", kick=("ರೈಲು ಮಾರ್ಗಗಳು", "Railway lines"), big=("₹", 1439.47, CR, 2),
             lines=[("ಹೊಸ ಮಾರ್ಗ ಶಿವಮೊಗ್ಗ–ಶಿಕಾರಿಪುರ–ರಾಣೆಬೆನ್ನೂರು  ·  ₹994.47 ಕೋಟಿ (ಅಂದಾಜು)", "New line Shivamogga–Shikaripura–Ranebennur  ·  ₹994.47 crore (estimated)"),
                    ("ಬ್ರಾಡ್‌ಗೇಜ್, ಶಿವಮೊಗ್ಗ–ತಾಳಗುಪ್ಪ  ·  ₹280 ಕೋಟಿ", "Broad gauge, Shivamogga–Talaguppa  ·  ₹280 crore"),
                    ("ವಿದ್ಯುದೀಕರಣ, ಬೀರೂರು–ಶಿವಮೊಗ್ಗ–ತಾಳಗುಪ್ಪ  ·  ₹165 ಕೋಟಿ", "Electrification, Birur–Shivamogga–Talaguppa  ·  ₹165 crore")]),
        dict(mode="dark", sym="station", icons=["station", "depot", "ring"], kick=("ರೈಲು ನಿಲ್ದಾಣಗಳು", "Railway stations"), big=("₹", 248.38, CR, 2),
             lines=[("ಅಮೃತ್ ಭಾರತ್: ಶಿವಮೊಗ್ಗ, ಸಾಗರ, ತಾಳಗುಪ್ಪ  ·  ₹100 ಕೋಟಿ", "Amrit Bharat upgrades: Shivamogga, Sagara, Talaguppa  ·  ₹100 crore"),
                    ("ಕೋಟೆಗಂಗೂರು ಕೋಚಿಂಗ್ ಡಿಪೋ ಮತ್ತು ಟರ್ಮಿನಲ್  ·  ₹100 ಕೋಟಿ", "Coaching depot and terminal, Kotegangur  ·  ₹100 crore"),
                    ("ಶಿವಮೊಗ್ಗ ನಿಲ್ದಾಣದ ಮುಂದೆ ವರ್ತುಲ ರಸ್ತೆ  ·  ₹10 ಕೋಟಿ", "Ring road in front of Shivamogga station  ·  ₹10 crore")]),
        dict(mode="light", pic="trains", kick=("ನಿಲ್ದಾಣಗಳ ಸೌಲಭ್ಯ", "Station facilities"), big=("", 9, (" ನಿಲ್ದಾಣಗಳು", " stations"), 0),
             cap=("ಉದ್ದದ ಪ್ಲಾಟ್‌ಫಾರ್ಮ್, ಮೂಲ ಸೌಲಭ್ಯ  ·  ₹38 ಕೋಟಿ", "longer platforms and facilities  ·  ₹38 crore"),
             lines=[("ಶಿವಮೊಗ್ಗ, ವಿದ್ಯಾನಗರ, ಭದ್ರಾವತಿ, ಕುಂಸಿ, ಅರಸಾಳು,", "Shivamogga, Vidyanagar, Bhadravathi, Kumsi, Arasalu,"),
                    ("ಆನಂದಪುರ, ಸಾಗರ, ತಾಳಗುಪ್ಪ, ಬೈಂದೂರು ಮೂಕಾಂಬಿಕಾ", "Anandapura, Sagara, Talaguppa, Byndoor Mookambika")]),
        dict(mode="dark", pic="museum-front", side="right", kick=("ಅರಸಾಳು ರೈಲು ನಿಲ್ದಾಣ", "Arasalu station"),
             title=("‘ಮಾಲ್ಗುಡಿ ಡೇಸ್’ ಮಾದರಿ ನಿಲ್ದಾಣ", "“Malgudi Days” model station"),
             cap=("ಹಳೆಯ ನಿಲ್ದಾಣದ ಪುನರುಜ್ಜೀವನ  ·  ₹38 ಲಕ್ಷ", "the old station restored  ·  ₹38 lakh")),
    ]),
    # 3 ------------------------------------------------------------------ airport
    (("ವಿಮಾನ ನಿಲ್ದಾಣ", "Airport"), [
        dict(mode="dark", pic="air-edit", dolly=True, side="bottom", tr="lotus", kick=("ಸೋಗಾನೆ, ಶಿವಮೊಗ್ಗ", "Sogane, Shivamogga"),
             title=("ರಾಷ್ಟ್ರಕವಿ ಕುವೆಂಪು ವಿಮಾನ ನಿಲ್ದಾಣ", "Rashtrakavi Kuvempu Airport"), cap=("₹449 ಕೋಟಿ ವೆಚ್ಚ", "built at ₹449 crore")),
        dict(mode="light", pic="air-runway", roll=True, tr="flash", kick=("ರನ್‌ವೇ", "Runway"), big=("", 3.2, (" ಕಿ.ಮೀ.", " km"), 1),
             cap=("ರಾಜ್ಯದ ಎರಡನೇ ಅತಿ ಉದ್ದದ ರನ್‌ವೇ", "the second-longest runway in the state")),
        dict(mode="dark", pic="air-terminal", fy=.4, pic2="pmvisit", fy2=.3, side="bottom", pan=0, kick=("ಉದ್ಘಾಟನೆ", "Inauguration"),
             title=("27 ಫೆಬ್ರವರಿ 2023", "27 February 2023"), cap=("ಪ್ರಧಾನ ಮಂತ್ರಿಗಳಿಂದ ಉದ್ಘಾಟನೆ", "opened by the Prime Minister")),
        dict(mode="light", sym="plane", icons=["plane"], kick=("ಹಾರಾಟ ಆರಂಭ", "First flight"),
             title=("31 ಆಗಸ್ಟ್ 2023", "31 August 2023"), cap=("ಮೊದಲ ವಾಣಿಜ್ಯ ವಿಮಾನ", "the first commercial flight")),
    ]),
    # 4 ------------------------------------------------------------------ temples (opens with TempleIntro and Blessing)
    (("ದೇವಾಲಯಗಳು", "Temples"), [
        dict(mode="dark", pic="halls", print=True, kick=("ಸಮುದಾಯ ಭವನಗಳು", "Community halls"),
             big=("", 965, (" ಭವನಗಳು", " halls"), 0), cap=("ಸುಮಾರು ₹435.26 ಕೋಟಿ", "about ₹435.26 crore")),
        dict(mode="light", pic="n-sigandurgate", print=True, kick=("ಶ್ರೀ ಕ್ಷೇತ್ರ ಸಿಗಂದೂರು", "Sri Kshetra Sigandur"),
             big=("₹", 423.15, CR, 2), cap=("ಶರಾವತಿ ಹಿನ್ನೀರಿಗೆ ಸಿಗಂದೂರು ಸೇತುವೆ", "the Sigandur bridge over the Sharavathi backwaters")),
        dict(mode="dark", pic="n-kollur-court", seq="cablecar", kick=("ಕೊಡಚಾದ್ರಿ – ಕೊಲ್ಲೂರು", "Kodachadri – Kollur"),
             big=("₹", 320, CR, 0), cap=("ಕೇಬಲ್ ಕಾರ್  ·  3.80 ಕಿ.ಮೀ. ರೋಪ್‌ವೇ", "cable car  ·  a 3.80 km ropeway")),
        dict(mode="light", pic="n-kollur-aerial", print=True, kick=("ಕೊಲ್ಲೂರು", "Kollur"),
             title=("ಕೊಡಚಾದ್ರಿಯಿಂದ ಕೊಲ್ಲೂರಿಗೆ", "From Kodachadri to Kollur"), cap=("ಪ್ರವಾಸ ಮತ್ತು ಸಾರಿಗೆ ಯೋಜನೆ", "a tourism and transport project")),
        dict(mode="dark", pic="t-swamiji", fy=.35, side="bottom", pan=0, kick=("ದೇವಾಲಯಗಳು ಮತ್ತು ಅವುಗಳ ಸಬಲೀಕರಣ", "Temples and their empowerment"),
             title=("ಜನರ ಜೀವನಮಟ್ಟದ ಉನ್ನತಿಗಾಗಿ", "Enhancing the lifestyle of people")),
    ]),
    # 5 ------------------------------------------------------------------ education
    (("ಶಿಕ್ಷಣ ಅಭಿವೃದ್ಧಿ", "Education development"), [
        dict(mode="dark", pic="n-iruvakki", kick=("ಇರುವಕ್ಕಿ, ಸಾಗರ", "Iruvakki, Sagara"),
             title=("ಕೃಷಿ ಮತ್ತು ತೋಟಗಾರಿಕೆ ವಿಶ್ವವಿದ್ಯಾಲಯ", "Agriculture and Horticulture University"),
             cap=("787 ಎಕರೆ  ·  ಕೆಳದಿ ಶಿವಪ್ಪ ನಾಯಕರ ಹೆಸರು", "787 acres  ·  renamed after Keladi Shivappa Nayaka")),
        dict(mode="light", pic="students", kick=("ಕೇಂದ್ರೀಯ ವಿದ್ಯಾಲಯ, ಸಂತೆಕಡೂರು", "Kendriya Vidyalaya, Santekadur"), big=("₹", 18, CR, 0),
             cap=("9.36 ಎಕರೆ  ·  ಸ್ಥಾಪನೆ", "9.36 acres  ·  established"),
             lines=[("ತೇವರ ಚಟ್ನಹಳ್ಳಿಯಲ್ಲಿ ಕೇಂದ್ರೀಯ ವಿದ್ಯಾಲಯ ಆರಂಭಕ್ಕೆ ಕ್ರಮ", "Steps to start a Kendriya Vidyalaya at Tevara Chatnahalli"),
                    ("ಭದ್ರಾವತಿ ಆರ್‌ಎಎಫ್ ಪ್ರದೇಶದಲ್ಲಿ ಕೇಂದ್ರೀಯ ವಿದ್ಯಾಲಯ (ಪ್ರಸ್ತಾವ)", "Kendriya Vidyalaya, RAF area, Bhadravathi (proposed)")]),
        dict(mode="dark", pic="khelo", kick=("ಕ್ರೀಡೆ ಮತ್ತು ಕೌಶಲ", "Sports and skills"), title=("ಒಳಾಂಗಣ ಕ್ರೀಡಾಂಗಣಗಳು", "Indoor stadiums"),
             lines=[("ಸಹ್ಯಾದ್ರಿ ಕಾಲೇಜು, ಶಿವಮೊಗ್ಗ  ·  ₹4 ಕೋಟಿ", "Sahyadri College, Shivamogga  ·  ₹4 crore"),
                    ("ಶಿಕಾರಿಪುರ, ಶಿರಾಳಕೊಪ್ಪ (ಖೇಲೋ ಇಂಡಿಯಾ)  ·  ₹3.5 ಕೋಟಿ", "Shikaripura and Shiralakoppa (Khelo India)  ·  ₹3.5 crore"),
                    ("ಪಿಎಂ ಕೌಶಲ ವಿಕಾಸ ತರಬೇತಿ: 2,660 ನೋಂದಣಿ", "PM Kaushal Vikas skill training: 2,660 registrations")]),
        # PM-USP scholarships: from the Ministry of Education's answer to his Lok Sabha question (the user's video;
        # Lok Sabha unstarred question No. 1034, answered on 28.12.2026). Shown as the answer to his question, not as his scheme.
        # taken out at the client's request (2 January 2027). It stays in the list so that the chapter keeps its beat map
        # and its music: its two bars go to the page before it, and the music has no cut there (page_cuts below).
        dict(mode="light", glyph="edu", skip=True, kick=("ಕಾಲೇಜು ಮತ್ತು ವಿಶ್ವವಿದ್ಯಾಲಯಗಳು", "Colleges and universities"),
             title=("ರಾಷ್ಟ್ರೀಯ ರಕ್ಷಾ ವಿಶ್ವವಿದ್ಯಾಲಯ", "Rashtriya Raksha University"), cap=("ಕ್ಯಾಂಪಸ್, ನವುಲೆ ರಾಗಿಗುಡ್ಡ", "campus, Navule Ragigudda"),
             lines=[("ಆಯುಷ್ ವಿಶ್ವವಿದ್ಯಾಲಯ, ಸೋಗಾನೆ  ·  100 ಎಕರೆ", "Ayush University, Sogane  ·  100 acres"),
                    ("ವಿಜ್ಞಾನ ಕೇಂದ್ರ ಮತ್ತು ಇನ್ನೋವೇಶನ್ ಹಬ್, ಶಿವಮೊಗ್ಗ", "Science Centre and Innovation Hub, Shivamogga"),
                    ("ಶಿಕಾರಿಪುರ, ಶಿರಾಳಕೊಪ್ಪ ಪ್ರಥಮ ದರ್ಜೆ ಕಾಲೇಜುಗಳ ಉನ್ನತೀಕರಣ", "First grade colleges upgraded, Shikaripura and Shiralakoppa")]),
        dict(mode="dark", pic="schoolwalk", kick=("ಪಿಎಂ ಶ್ರೀ", "PM SHRI"), big=("", 9, (" ಶಾಲೆಗಳು", " schools"), 0),
             cap=("ಅಭಿವೃದ್ಧಿ  ·  ₹4.77 ಕೋಟಿ", "developed  ·  ₹4.77 crore"),
             lines=[("ಶಿಕಾರಿಪುರ, ಶಿರಾಳಕೊಪ್ಪದಲ್ಲಿ ಮೊರಾರ್ಜಿ ವಸತಿ ಶಾಲೆಗಳು", "Morarji residential schools, Shikaripura and Shiralakoppa")]),
        dict(mode="light", pic="n-iruvakki", kick=("ಪಿಎಂ-ಯುಎಸ್‌ಪಿ ವಿದ್ಯಾರ್ಥಿವೇತನ · ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ", "PM-USP scholarships · Shivamogga district"),
             big=("", 2832, (" ವಿದ್ಯಾರ್ಥಿವೇತನ", " awards"), 0), cap=("5 ವರ್ಷಗಳಲ್ಲಿ  ·  ₹3.592 ಕೋಟಿ", "in 5 years  ·  ₹3.592 crore"),
             lines=[("ಸಂಸದರ ಲೋಕಸಭೆ ಪ್ರಶ್ನೆಗೆ ಶಿಕ್ಷಣ ಸಚಿವಾಲಯದ ಉತ್ತರ", "The Ministry of Education's answer to his question"),
                    ("ಲೋಕಸಭೆ ಚುಕ್ಕೆ ಗುರುತಿಲ್ಲದ ಪ್ರಶ್ನೆ ಸಂ. 1034  ·  28.12.2026", "Lok Sabha unstarred question No. 1034  ·  28.12.2026")],
             panel=("stems", dict(title=("ವರ್ಷವಾರು ವಿದ್ಯಾರ್ಥಿವೇತನಗಳು", "Scholarships, year by year"),
                                 sub=("ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ  ·  ಹೊಸ + ನವೀಕರಣ", "Shivamogga district  ·  fresh + renewal"),
                                 years=("2021-22", "2022-23", "2023-24", "2024-25", "2025-26"), values=(587, 605, 294, 745, 601),
                                 vmax=800,
                                 foot=("ಕರ್ನಾಟಕ: 5 ವರ್ಷಗಳಲ್ಲಿ 62,814 ವಿದ್ಯಾರ್ಥಿವೇತನ  ·  ₹78.886 ಕೋಟಿ", "Karnataka: 62,814 awards in 5 years  ·  ₹78.886 crore")))),
        dict(mode="dark", pic="students", kick=("ಪಿಎಂ-ಯುಎಸ್‌ಪಿ ಕೇಂದ್ರ ವಲಯ ವಿದ್ಯಾರ್ಥಿವೇತನ ಯೋಜನೆ", "PM-USP Central Sector Scholarship Scheme"),
             title=("ಆರ್ಥಿಕ ಅಡೆತಡೆಗಳಿಲ್ಲದ\nವ್ಯಾಸಂಗ", "Study without\nfinancial barriers"),
             rows=[("50%", ("ಸ್ಥಾನಗಳು ವಿದ್ಯಾರ್ಥಿನಿಯರಿಗೆ ಮೀಸಲು", "of slots earmarked for girls")),
                   (("80ನೇ", "80th"), ("ಪರ್ಸೆಂಟೈಲ್ ಮೇಲ್ಪಟ್ಟು, 12ನೇ ತರಗತಿ (ವಿಭಾಗವಾರು)", "percentile and above in Class XII (stream-wise)")),
                   (("₹4.5 ಲಕ್ಷ", "₹4.5 lakh"), ("ಕುಟುಂಬದ ವಾರ್ಷಿಕ ಆದಾಯ ಮಿತಿ", "family income limit a year")),
                   ("5%", ("ಮೀಸಲಾತಿ: ಮಾನದಂಡ ಅಂಗವಿಕಲತೆ ಹೊಂದಿರುವವರಿಗೆ", "reservation: benchmark disabilities")),
                   (("ಡಿಬಿಟಿ", "DBT"), ("ಆಧಾರ್ ಜೋಡಿತ ಬ್ಯಾಂಕ್ ಖಾತೆಗೆ ನೇರ ವರ್ಗಾವಣೆ", "to Aadhaar-seeded bank accounts"))],
             panel=("hbars", dict(head=("ವಿದ್ಯಾರ್ಥಿವೇತನ ನೆರವು", "Scholarship assistance"), vmax=20000,
                                  items=[("₹", 12000, ("ವರ್ಷಕ್ಕೆ", "a year"), ("ಪದವಿ", "Undergraduate"), ("ಮೊದಲ 3 ವರ್ಷ", "first 3 years")),
                                         ("₹", 20000, ("ವರ್ಷಕ್ಕೆ", "a year"), ("ಸ್ನಾತಕೋತ್ತರ", "Postgraduate"), ""),
                                         ("₹", 20000, ("ವರ್ಷಕ್ಕೆ", "a year"), ("ತಾಂತ್ರಿಕ", "Technical"),
                                          ("4 ಮತ್ತು 5ನೇ ವರ್ಷ (ಬಿ.ಇ./ಬಿ.ಟೆಕ್: 4ನೇ ವರ್ಷ ಮಾತ್ರ)", "4th and 5th year (B.E./B.Tech: 4th only)"))],
                                  foot=("ಅರ್ಜಿ: scholarships.gov.in  ·  50% ಅಂಕ, 75% ಹಾಜರಾತಿಯೊಂದಿಗೆ 5 ವರ್ಷಗಳವರೆಗೆ ನವೀಕರಣ",
                                        "Apply at scholarships.gov.in  ·  renewable up to 5 years with 50% marks and 75% attendance")))),
    ]),
    # 6 ------------------------------------------------------------------ tourism
    (("ಪ್ರವಾಸೋದ್ಯಮ ಅಭಿವೃದ್ಧಿ", "Tourism development"), [
        dict(mode="light", pic="jogview", wide=.95, fade=(760, 1000), kick=("ಪ್ರವಾಸೋದ್ಯಮ ಕಾಮಗಾರಿಗಳು", "Tourism works"), big=("₹", 480.85, CR, 2),
             cap=("ಒಟ್ಟು ಸುಮಾರು, ಕೊಡಚಾದ್ರಿ–ಕೊಲ್ಲೂರು ಕೇಬಲ್ ಕಾರ್ ಸೇರಿ", "about, in all, with the Kodachadri–Kollur cable car"),
             lines=[("ಹುಚ್ಚರಾಯಸ್ವಾಮಿ ದೇವಸ್ಥಾನ  ·  ಬಳ್ಳಿಗಾವಿ  ·  ಈಸೂರು ಸ್ಮಾರಕ", "Huccharayaswamy Temple  ·  Balligavi  ·  Isuru memorial"),
                    ("ಕೋಟಿ ಚೆನ್ನಯ ಥೀಮ್ ಪಾರ್ಕ್  ·  9 ಎಕರೆ", "Koti Chennayya theme park  ·  9 acres")]),
        dict(mode="dark", pic="n-jog", kick=("ಜೋಗ ಜಲಪಾತ", "Jog Falls"), big=("₹", 81, CR, 0), cap=("ಸಮಗ್ರ ಅಭಿವೃದ್ಧಿ", "overall development")),
        dict(mode="dark", pic="n-udutadi", kick=("ಉಡುತಡಿ", "Udutadi"), big=("₹", 49, CR, 0),
             cap=("ಅಕ್ಕಮಹಾದೇವಿ ಜನ್ಮಸ್ಥಳದ ಸಮಗ್ರ ಅಭಿವೃದ್ಧಿ", "Akkamahadevi's birthplace, overall development")),
        dict(mode="light", pic="n-someshwara", print=True, kick=("ಕಡಲತೀರಗಳು", "Beaches"), big=("₹", 25, CR, 0),
             cap=("ಮರವಂತೆ ಮತ್ತು ಸೋಮೇಶ್ವರ ಕಡಲತೀರ ಅಭಿವೃದ್ಧಿ", "Maravanthe and Someshwara beach development")),
        dict(mode="dark", pic="lioness", fx=.3, kick=("ತ್ಯಾವರೆಕೊಪ್ಪ", "Tyavarekoppa"), big=("₹", 5, CR, 0),
             cap=("ಹುಲಿ ಮತ್ತು ಸಿಂಹಧಾಮ: ಕಾಡೆಮ್ಮೆ ಸಫಾರಿ, ಪ್ರಾಣಿ ಆವರಣಗಳು", "tiger and lion safari: bison safari and animal enclosures")),
        dict(mode="light", pic="jogplan", kick=("ಸಾಹಸ ಚಟುವಟಿಕೆ", "Adventure"), big=("₹", 85, LAKH, 0), cap=("ಜೋಗ ಜಲಪಾತದಲ್ಲಿ ಜಿಪ್ ಲೈನ್", "a zip line at Jog Falls")),
    ]),
    # 7 ------------------------------------------------------------------ smart city
    (("ಸ್ಮಾರ್ಟ್ ಸಿಟಿ ಯೋಜನೆಗಳು", "Smart City projects"), [
        dict(mode="dark", pic="sc-pm", side="bottom", pan=0, kick=("ಶಿವಮೊಗ್ಗ", "Shivamogga"), big=("", 73, (" ಯೋಜನೆಗಳು", " projects"), 0),
             cap=("ಸ್ಮಾರ್ಟ್ ಸಿಟಿ ಯೋಜನೆಯಡಿ  ·  ₹990 ಕೋಟಿ", "under the Smart City scheme  ·  ₹990 crore"),
             lines=[("27 ಫೆಬ್ರವರಿ 2023: 44 ಯೋಜನೆಗಳು ಪ್ರಧಾನ ಮಂತ್ರಿಗಳಿಂದ ಉದ್ಘಾಟನೆ", "27 February 2023: 44 of them opened by the Prime Minister")]),
        dict(mode="light", sym="parking", icons=["parking", "park", "bicycle"], models=["parking"], kick=("ಸ್ಮಾರ್ಟ್ ಸಿಟಿ ಕಾಮಗಾರಿಗಳು", "Smart City works"),
             lines=[("ಶಿವಪ್ಪ ನಾಯಕ ವೃತ್ತದ ಬಳಿ ಬಹುಮಹಡಿ ವಾಹನ ನಿಲುಗಡೆ", "Multi-level parking near Shivappa Nayaka Circle"),
                    ("ತುಂಗಾ ತಡೆಗೋಡೆ ಬಳಿ ವಾಕಿಂಗ್ ಟ್ರ್ಯಾಕ್, ಉದ್ಯಾನ, ಜಿಮ್, ಗ್ರಂಥಾಲಯ", "Walking track, park, gym and library by the Tunga retaining wall"),
                    ("ಸಾರ್ವಜನಿಕ ಬೈಸಿಕಲ್  ·  ಕುಡಿಯುವ ನೀರು", "Public bicycles  ·  drinking water")]),
        dict(mode="light", pic="n-podium", side="right", fx=.3, kick=("ಅಮೃತ್", "AMRUT"), big=("₹", 328.25, CR, 2),
             cap=("ಕುಡಿಯುವ ನೀರು, ಒಳಚರಂಡಿ, ಉದ್ಯಾನ, ಕೆರೆಗಳು", "drinking water, drainage, parks and lakes"),
             lines=[("ಭದ್ರಾವತಿ ₹158 ಕೋಟಿ + ₹4.05 ಕೋಟಿ", "Bhadravathi ₹158 crore + ₹4.05 crore"),
                    ("ಸಾಗರ ₹26.43 ಕೋಟಿ + ₹57.08 ಕೋಟಿ", "Sagara ₹26.43 crore + ₹57.08 crore"),
                    ("ಸೊರಬ ₹72.53 ಕೋಟಿ  ·  ಹೊಸನಗರ ₹10.16 ಕೋಟಿ", "Sorabha ₹72.53 crore  ·  Hosanagara ₹10.16 crore")]),
        dict(mode="dark", sym="riverwall", tr="door", kick=("ತುಂಗಾ ನದಿ", "Tunga river"), big=("₹", 70, CR, 0),
             cap=("ತಡೆಗೋಡೆ, ಶಿವಮೊಗ್ಗ ನಗರ ಮತ್ತು ಮತ್ತೂರು", "retaining wall, Shivamogga city and Mattur")),
    ]),
    # 8 ------------------------------------------------------------------ VISL and MPM
    (("ವಿಐಎಸ್‌ಎಲ್ ಪುನಶ್ಚೇತನ, ಭದ್ರಾವತಿ", "VISL revival, Bhadravathi"), [
        dict(mode="dark", pic="visl", kick=("ಭದ್ರಾವತಿ", "Bhadravathi"), title=("ವಿಐಎಸ್‌ಎಲ್ ಕಾರ್ಖಾನೆ", "The VISL steel plant"),
             cap=("ಕೇಂದ್ರದ ಮೇಲೆ ನಿರಂತರ ಒತ್ತಡದಿಂದ ಮುಚ್ಚುವುದು ತಪ್ಪಿತು", "kept from closing after constant pressure on the Centre"),
             lines=[("ಶಾಶ್ವತ ಪರಿಹಾರಕ್ಕೆ ಹೂಡಿಕೆ ತರಲು ನಿರಂತರ ಪ್ರಯತ್ನ", "Continued efforts to bring in investment for a permanent solution")]),
        dict(mode="light", pic="visl", fx=.8, kick=("ಉತ್ಪಾದನೆ", "Production"),
             title=("ವಾರ್ಷಿಕ ಉತ್ಪಾದನೆಗೆ ಹಣ ಬಿಡುಗಡೆ", "Funds released for annual production"),
             lines=[("ಬಾರ್ ಮಿಲ್  ·  ಪ್ರೈಮರಿ ಮಿಲ್  ·  ಫೋರ್ಜ್ ಪ್ಲಾಂಟ್", "Bar mill  ·  primary mill  ·  forge plant")]),
        dict(mode="dark", pic="visl", fx=.9, kick=("ಗುತ್ತಿಗೆ ಕಾರ್ಮಿಕರು", "Contract workers"),
             big=("", 1500, (" ಮಂದಿ", " workers"), 0), cap=("ಸುಮಾರು 1,500 ಮಂದಿಗೆ ಪಿಎಫ್, ಇಎಸ್‌ಐ, ಎಲ್ಲ ಸೌಲಭ್ಯ", "about 1,500 to get PF, ESI and all benefits"),
             lines=[("ಕೋವಿಡ್ ವೇಳೆ ಸ್ಥಗಿತಗೊಂಡಿದ್ದ ಆಮ್ಲಜನಕ ಘಟಕ ಪುನರಾರಂಭ", "The stopped oxygen unit was restarted during Covid")]),
        dict(mode="light", glyph="ind", kick=("ಎಂಪಿಎಂ ಕಾರ್ಖಾನೆ, ಭದ್ರಾವತಿ", "MPM factory, Bhadravathi"),
             big=("", 20000, (" ಹೆಕ್ಟೇರ್", " ha"), 0), cap=("ಅರಣ್ಯ ಭೂಮಿ ಗುತ್ತಿಗೆ 40 ವರ್ಷ ವಿಸ್ತರಣೆ (2020)", "forest land lease extended for 40 years (2020)"),
             lines=[("ಮುಚ್ಚುವಾಗ ಇದ್ದ ನೌಕರರ ಖಾತೆಗಳಿಗೆ ಪರಿಹಾರ", "Closure compensation paid into employees' accounts"),
                    ("140 ನಿಯೋಜಿತ ನೌಕರರು ಅದೇ ಇಲಾಖೆಗಳಲ್ಲಿ ಮುಂದುವರಿಯಲು ಕ್ರಮ", "Steps to keep 140 deputed employees in their departments")]),
    ]),
    # 9 ------------------------------------------------------------------ Byndoor (proposals, from government pages)
    (("ಬೈಂದೂರು ಬಂದರು: ಪ್ರಸ್ತಾವನೆಗಳು", "Byndoor Port: proposals"), [
        dict(mode="dark", pic="u-coast", fy=.6, kick=("ಪ್ರಸ್ತಾವನೆ", "Proposal"), title=("ಬೈಂದೂರು ಬಹುಉದ್ದೇಶ ಬಂದರು", "Byndoor multipurpose harbour"),
             cap=("ಅಂದಾಜು ವೆಚ್ಚ ₹208 ಕೋಟಿ  ·  ಸುಮಾರು 9 ಎಕರೆ", "tentative cost ₹208 crore  ·  about 9 acres"),
             lines=[("ಮೂಲ: ಸಾಗರಮಾಲಾ, ಕರ್ನಾಟಕ ಕಡಲ ಮಂಡಳಿ", "Source: Sagarmala, Karnataka Maritime Board")]),
        dict(mode="dark", sym="boat", icons=["boat"], kick=("ಗಂಗೊಳ್ಳಿ", "Gangolli"), big=("₹", 22.18, CR, 2),
             cap=("ಮೀನುಗಾರಿಕೆ ಬಂದರು ಆಧುನೀಕರಣ (ಪಿಎಂಎಂಎಸ್‌ವೈ)", "fishing harbour modernisation (PMMSY)"),
             lines=[("ಕೇಂದ್ರದ ಪಾಲು ₹13.30 ಕೋಟಿ  ·  ಮೂಲ: ಪಿಐಬಿ, ಡಿಸೆಂಬರ್ 2024", "Central share ₹13.30 crore  ·  source: PIB, December 2024")]),
        dict(mode="light", pic="b-plans", fx=.45, fy=.3, kick=("ಪ್ರಸ್ತಾವನೆಗಳು", "Proposals"), big=("₹", 11, CR, 0),
             cap=("ಸೀಪ್ಲೇನ್ ಸಂಪರ್ಕ (ಅಂದಾಜು ವೆಚ್ಚ)", "seaplane link (tentative cost)"),
             lines=[("ಬೈಂದೂರು ಕಡಲತೀರದಲ್ಲಿ ಮರೀನಾ: 2023-24ರ ರಾಜ್ಯ ಬಜೆಟ್‌ನಲ್ಲಿ ಘೋಷಣೆ", "A marina at Byndoor beach: announced in the 2023-24 state budget")]),
        dict(mode="light", sym="berth", icons=["berth"], kick=("ಗಂಗೊಳ್ಳಿ", "Gangolli"), title=("ಕರಾವಳಿ ಬರ್ತ್ (ಪ್ರಸ್ತಾವ)", "Coastal berth (proposed)"),
             cap=("ಆರಂಭದಲ್ಲಿ ವರ್ಷಕ್ಕೆ ಸುಮಾರು 16 ಲಕ್ಷ ಟನ್", "about 1.6 million tonnes a year at first"),
             lines=[("ಮುಂದೆ ಸುಮಾರು 28 ಲಕ್ಷ ಟನ್‌ವರೆಗೆ", "rising to about 2.8 million tonnes")]),
    ]),
]


def page_cuts(k, cuts):
    """The bars of chapter k (0-based) at which a page starts, from beats.CUTS[k] (one per item): a page taken out
    (skip=True) starts none, as its bars go to the page before it. The scores put their crash on these bars only."""
    return tuple(b for b, it in zip(cuts, CHAPTERS[k][1]) if not it.get("skip"))


# ---------------------------------------------------------------- the closing slideshow
# The photos of the closing slideshow, in order: the film's 8:19-8:31 and, in every short, between the chapter and the
# thank-you card. The client's thanksgiving photos replace the work photos here. However many there are, the slideshow
# fills the closing march's 30 beats (15 s of the timeline, 18.75 s of film): each photo gets a whole number of beats,
# shared as evenly as the count allows (15 photos: 2 beats each), and music.py puts a taiko hit on each cut.
THANKS = ["n-sigandurbridge", "n-robring", "n-trainhills", "air1", "pmvisit", "loksabha", "n-kollur-court", "portrait3",
          "n-iruvakki", "n-jog", "n-udutadi", "b-plans", "n-kadadakatte", "rally", "greet1"]
THANKS_FRAMED = ("loksabha", "portrait3")       # shown whole, framed on their own blurred copy (too narrow to fill)
THANKS_FOCUS = {"n-kadadakatte": .85}           # where a tall photo is cropped to fill the frame (the rest at .35)


def thanks_beats(n=None):
    """Beats of the closing march (30 in all) for each of n photos, spread as evenly as possible."""
    n = len(THANKS) if n is None else n
    assert 1 <= n <= 30, n
    return [(30 * (i + 1)) // n - (30 * i) // n for i in range(n)]
