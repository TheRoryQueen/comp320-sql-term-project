"""Hand-checked catalog of The Uncensored Library's articles.

This file holds only metadata: which Minecraft books (by their x, y, z position in the
map) make up each article, in which language and in what order, plus the writer, outlet,
year and censorship history. The article texts themselves are read from RSF's map by
import_library.py and never committed.

Censorship facts come from the room introduction books RSF wrote for each wing unless
marked otherwise.
"""


def A(room, title, lang, parts, writer=None, outlet=None, year=None, tr=None, ev=(), summary=None, titles=None):
    """titles: the title of each translation, when it differs from `title` (which is used for English)."""
    return dict(room=room, title=title, lang=lang, parts=parts, writer=writer, outlet=outlet,
                year=year, tr=tr or {}, ev=list(ev), summary=summary, titles=titles or {})


# writer: (birth_year, home country, status)
WRITERS = {
    "Jamal Khashoggi":        (1958, "Saudi Arabia", "killed"),
    "Javier Valdez Cárdenas": (1967, "Mexico", "killed"),
    "Nguyen Van Dai":         (1969, "Vietnam", "exiled"),
    "Dawit Isaak":            (1964, "Eritrea", "imprisoned"),
    "Elaheh Mohammadi":       (None, "Iran", "active"),
    "Alexander Skobov":       (None, "Russia", "imprisoned"),
}

# outlet: (country, url)
OUTLETS = {
    "Charter 97": ("Belarus", "https://charter97.org"),
    "Belsat": ("Belarus", "https://belsat.eu"),
    "Zerkalo": ("Belarus", "https://news.zerkalo.io"),
    "Buro Media": ("Belarus", None),
    "Grani.ru": ("Russia", "https://graniru.org"),
    "OVD-Info": ("Russia", "https://ovd.info"),
    "Mediazona": ("Russia", "https://zona.media"),
    "Meduza": ("Russia", "https://meduza.io"),
    "The Insider": ("Russia", "https://theins.ru"),
    "Verstka": ("Russia", "https://verstka.media"),
    "The New Tab": ("Russia", None),
    "Reporters Without Borders": ("France", "https://rsf.org"),
    "The Washington Post": ("United States", "https://www.washingtonpost.com"),
    "Iran International": ("Iran", "https://www.iranintl.com"),
    "Setit": ("Eritrea", None),
    "Ríodoce": ("Mexico", "https://riodoce.mx"),
    "Mada Masr": ("Egypt", "https://www.madamasr.com"),
    "Al Manassa": ("Egypt", "https://manassa.news"),
    "GGN (Jornal GGN)": ("Brazil", "https://jornalggn.com.br"),
    "The Intercept Brasil": ("Brazil", "https://www.intercept.com.br"),
    "The Associated Press": ("United States", "https://apnews.com"),
    "The Guardian": ("United Kingdom", "https://www.theguardian.com"),
    "Freedom of the Press Foundation": ("United States", "https://freedom.press"),
    "WFTV": ("United States", "https://www.wftv.com"),
    "VOA News": ("United States", "https://www.voanews.com"),
    "NPR": ("United States", "https://www.npr.org"),
    "Public Knowledge": ("United States", "https://publicknowledge.org"),
    "Axios": ("United States", "https://www.axios.com"),
    "Foundation for Individual Rights and Expression": ("United States", "https://www.thefire.org"),
    "WABE": ("United States", "https://www.wabe.org"),
    "CBS": ("United States", "https://www.cbs.com"),
    "U.S. Global Change Research Program": ("United States", None),
}

# censorship events that apply to every article from an outlet:
# (action, reason, year_start, year_end, notes)
OUTLET_EVENTS = {
    "Charter 97": [("blocked", "political", 2018, None, "Website blocked in Belarus since 24 January 2018; labeled an \"extremist group\" in 2022")],
    "Grani.ru": [("blocked", "political", 2014, None, "Blocked on 13 March 2014 under the Lugovoy law, without a court order")],
    "Mada Masr": [("blocked", "political", 2017, None, "Website blocked in Egypt since May 2017")],
    "Al Manassa": [("other", "political", 2020, None, "Raided by Egyptian authorities in 2020; editor Nora Younis arrested")],
    "Setit": [("outlet_shut_down", "political", 2001, None, "All independent media in Eritrea banned since September 2001")],
    "Iran International": [("other", "political", 2022, None, "Forced to close its London offices after serious threats in 2022 and relocate to Washington")],
    # not from the room books, but widely reported:
    "Meduza": [("blocked", "political", 2022, None, "Blocked in Russia in March 2022")],
    "Mediazona": [("blocked", "political", 2022, None, "Blocked in Russia in March 2022")],
    "OVD-Info": [("blocked", "political", 2021, None, "Website blocked in Russia in December 2021")],
}

# censorship events that apply to every article by a writer
WRITER_EVENTS = {
    "Jamal Khashoggi": [("writer_exiled", "political", 2017, None, "Fled to the United States after his column was cancelled and he was banned from Twitter"),
                        ("writer_killed", "political", 2018, None, "Killed inside the Saudi consulate in Istanbul on 2 October 2018")],
    "Nguyen Van Dai": [("writer_jailed", "political", 2015, 2018, "Arrested 16 December 2015, sentenced to 15 years in April 2018"),
                       ("writer_exiled", "political", 2018, None, "Released and exiled to Germany; Vietnam issued a new arrest warrant in November 2025")],
    "Dawit Isaak": [("writer_jailed", "political", 2001, None, "Arrested 23 September 2001 with ten other journalists; held incommunicado ever since")],
    "Elaheh Mohammadi": [("writer_jailed", "political", 2022, 2024, "Imprisoned for reporting on Jina Mahsa Amini's funeral; later freed on bail")],
    "Alexander Skobov": [("writer_jailed", "political", 2024, None, "Arrested in 2024 over his writing")],
    "Javier Valdez Cárdenas": [("writer_killed", "political", 2017, None, "Killed by unidentified gunmen on 23 May 2017")],
}

ARTICLES = [
    # ---------------- Belarus ----------------
    A("Belarus", "Natallia Radzina Asks Belarusians to Demand from Authorities to Unblock Charter 97 and Other Websites", "Belarusian",
      [(997, 53, 1558)], outlet="Charter 97", year=2020, tr={"English": [(1028, 53, 1555)]}),
    A("Belarus", "Illegal Court Sentenced Belsat Journalists Andreeva and Chultsova to Two Years in Jail", "Belarusian",
      [(997, 53, 1561)], outlet="Charter 97", year=2021, tr={"English": [(1029, 53, 1564)]}),
    A("Belarus", "Searches of Journalists, Activists, and Human Rights Defenders Are Being Carried Out All over Belarus", "Russian",
      [(997, 53, 1564)], outlet="Charter 97", year=2021, tr={"English": [(1029, 53, 1558)]}),
    A("Belarus", "Natallia Radzina: I Always Knew That Belarusians Would Show Their Might", "Belarusian",
      [(998, 53, 1555)], writer="Iryna Khalip", outlet="Charter 97", year=2020, tr={"English": [(1029, 53, 1561)]}),
    A("Belarus", "Charges Filed Against Tut.by Journalist Katerina Borisevich", "Belarusian",
      [(998, 53, 1567)], outlet="Charter 97", year=2020, tr={"English": [(1028, 53, 1567)]}),
    A("Belarus", "\"I Don't Care If They Throw Tomatoes at Me\": An Extensive Interview with Maria Kolesnikova", "Russian",
      [(1001, 54, 1560), (1001, 54, 1561), (1001, 54, 1562)], writer="Marina Zolotova", outlet="Zerkalo", year=2026,
      tr={"English": [(1025, 54, 1562), (1025, 54, 1561), (1025, 54, 1560)]}),
    A("Belarus", "Superflux Couriers: Getting Around Sanctions, Belarusians Bring European Luxury Cars to Russia", "Belarusian",
      [(1002, 54, 1558)], writer="Aliaksandr Yarashevich", outlet="Buro Media", year=2023,
      tr={"English": [(1024, 54, 1565), (1024, 54, 1564)]}),
    A("Belarus", "The Stench of Kerosene", "Belarusian",
      [(1002, 54, 1564), (1002, 54, 1565)], writer="Aliaksei Hulitski", outlet="Buro Media", year=2026,
      tr={"English": [(1024, 54, 1558), (1024, 54, 1557)]}),
    A("Belarus", "\"It's a Trademark of the Belarusian Authorities\": Is Minsk Continuing to Sell Sanctioned Wood to Europe?", "Belarusian",
      [(1003, 54, 1555)], writer="Arsen Rudenka", outlet="Belsat", year=2025, tr={"English": [(1023, 54, 1555)]}),
    A("Belarus", "\"They Shadowed Me Everywhere, Even to the Bathroom\": A Conversation with Natallia Padleuska", "Belarusian",
      [(1003, 54, 1567)], writer="Hanna Hanchar", outlet="Belsat", year=2025, tr={"English": [(1023, 54, 1567)]}),
    A("Belarus", "\"I Will Fight for Ukraine Anyway\": The Story of a Teenager Who Received Two Years for Trying to Join the Ukrainian Armed Forces", "Belarusian",
      [(1004, 54, 1553)], writer="Anna Kaltygina", outlet="Belsat", year=2025, tr={"English": [(1022, 54, 1553)]}),
    A("Belarus", "\"They Didn't Even Unfasten the Handcuffs in the Delivery Room\": How Babies Are Born in the Gomel Colony", "Belarusian",
      [(1004, 54, 1569)], writer="Hanna Hanchar", outlet="Belsat", year=2026, tr={"English": [(1022, 54, 1569)]}),

    # ---------------- Russia ----------------
    A("Russia", "\"The Authorities Are Sensing Their Impunity\": The Kremlin's Bureaucratic War on Journalism", "Russian",
      [(1172, 59, 1312)], outlet="OVD-Info", year=2024, tr={"English": [(1172, 59, 1308)]}),
    A("Russia", "11 Years of Occupation: Establishment of the Repressive Regime in Crimea", "Russian",
      [(1174, 59, 1314), (1175, 59, 1314), (1176, 59, 1314), (1177, 59, 1314)], outlet="OVD-Info", year=2025,
      tr={"English": [(1177, 59, 1306), (1176, 59, 1306), (1175, 59, 1306), (1174, 59, 1306)]}),
    A("Russia", "Raids, Politically Motivated Cases, and Procedural Violations: How the Draft Became a Tool of Repression", "Russian",
      [(1174, 60, 1311)], writer="Timur Khairutdinov", outlet="OVD-Info", year=2024, tr={"English": [(1174, 60, 1309)]}),
    A("Russia", "Law Enforcement Versus Human Rights Defenders: How the Russian State Persecutes Human Rights Defenders", "Russian",
      [(1176, 60, 1311), (1177, 60, 1311), (1178, 60, 1311), (1179, 60, 1311), (1180, 60, 1311), (1181, 60, 1311)], outlet="OVD-Info", year=2024,
      tr={"English": [(1181, 60, 1309), (1180, 60, 1309), (1179, 60, 1309), (1178, 60, 1309), (1177, 60, 1309), (1176, 60, 1309)]}),
    A("Russia", "Universities and the System: \"Groza\" Presents a Study on Russian Authorities' Pressure on Students and Academia", "Russian",
      [(1179, 59, 1314), (1180, 59, 1314), (1181, 59, 1314)], outlet="OVD-Info", year=2025,
      tr={"English": [(1181, 59, 1306), (1180, 59, 1306), (1179, 59, 1306)]}),
    A("Russia", "Extraordinary Fascism: How the Russian State Is Pursuing the \"Rehabilitation of Nazism\"", "Russian",
      [(1183, 59, 1312), (1184, 59, 1312)], outlet="OVD-Info", year=2025,
      tr={"English": [(1184, 59, 1308), (1183, 59, 1308)]}),
    A("Russia", "Threw a Snowball, Charged with \"Rehabilitating Nazism\"", "Russian",
      [(1193, 59, 1311)], writer="Evgeny Gedz", outlet="The New Tab", year=2025,
      tr={"English": [(1194, 59, 1309), (1193, 59, 1309)]}),
    A("Russia", "The Price of Bakhmut: The Toll of Russia's Bloodiest Battle Since WW2 and Wagner's Recruited Inmates", "Russian",
      [(1200, 59, 1318), (1201, 59, 1318)], writer="Dmitry Treshchanin", outlet="Mediazona", year=2023,
      tr={"English": [(1201, 59, 1314), (1200, 59, 1314)]}),
    A("Russia", "Russian Losses in the War with Ukraine: Mediazona Count", "Russian",
      [(1202, 59, 1319)], outlet="Mediazona", year=2026, tr={"English": [(1202, 59, 1313)]}),
    A("Russia", "Running from Wi-Fi to Wi-Fi: How Russian Regions Live Under Mobile Internet Shutdowns", "Russian",
      [(1204, 59, 1319)], writer="Olga Romashova", outlet="Mediazona", year=2026, tr={"English": [(1204, 59, 1313)]}),
    A("Russia", "Censoring Beslan: What Was Cut from the Russian Translation of C. J. Chivers' \"The School\"", "Russian",
      [(1205, 59, 1318), (1206, 59, 1318)], writer="Mika Golubovsky", outlet="Mediazona", year=2025,
      tr={"English": [(1206, 59, 1314), (1205, 59, 1314)]}),
    A("Russia", "\"He Began to Complain of Sharp Pain in the Stomach\": Documents Obtained by The Insider Confirm Navalny Was Poisoned in Prison", "Russian",
      [(1214, 59, 1304)], writer="Roman Dobrokhotov", outlet="The Insider", year=2024, tr={"English": [(1214, 59, 1302)]}),
    A("Russia", "Endless Measures", "Russian",
      [(1215, 59, 1316)], writer="Alexander Skobov", outlet="Grani.ru", year=2023, tr={"English": [(1215, 59, 1312)]}),
    A("Russia", "Expectations and Reality", "Russian",
      [(1217, 59, 1316)], writer="Boris Sokolov", outlet="Grani.ru", year=2023, tr={"English": [(1217, 59, 1312)]}),
    A("Russia", "\"Bring a Friend\": How Russians Earn Money by Sending Each Other to War", "Russian",
      [(1220, 59, 1327), (1221, 59, 1327)], writer="Anna Ryzhkova", outlet="Verstka", year=2025,
      tr={"English": [(1221, 59, 1323), (1220, 59, 1323)]}),
    A("Russia", "\"They Don't Care Who They Kill\": Inside the Execution Practices of the Russian Army", "Russian",
      [(1223, 59, 1327), (1224, 59, 1327)], writer="Ivan Zhadaev", outlet="Verstka", year=2025,
      tr={"English": [(1225, 59, 1323), (1224, 59, 1323), (1223, 59, 1323)]}),
    A("Russia", "\"What War?\": Independent Sociologists Spent Four Weeks in Kursk", "Russian",
      [(1227, 59, 1314), (1226, 59, 1314)], outlet="Meduza", year=2025,
      tr={"English": [(1227, 59, 1310), (1226, 59, 1310)]}),
    A("Russia", "\"Vladimir Putin Is Responsible for the Murder of My Husband\": Navalny Was Poisoned in Prison, His Widow Says", "Russian",
      [(1228, 59, 1315)], outlet="Meduza", year=2025, tr={"English": [(1228, 59, 1309)]}),
    A("Russia", "\"The Bureau's Niche Project\": How the FSB Gave Rise to Wartime Russia's Most Notorious Far-Right Group", "Russian",
      [(1230, 59, 1315)], writer="Andrey Pertsev", outlet="Meduza", year=2025, tr={"English": [(1230, 59, 1309)]}),
    A("Russia", "\"What's the Problem?\": Russia's Human Rights Chairman on Censorship, Blocked Apps, and Arrested Musicians", "Russian",
      [(1232, 59, 1314)], outlet="Meduza", year=2025, tr={"English": [(1232, 59, 1310)]}),
    A("Russia", "RSF Listed as \"Undesirable Organisation\" in Russia, Where the Kremlin Sees the Right to Information as a Threat", "English",
      [(1239, 59, 1321)], outlet="Reporters Without Borders", year=2025, tr={"Russian": [(1239, 59, 1323)]},
      titles={"Russian": "RSF причислена в России к числу «нежелательных организаций»: право на информацию Кремль рассматривает как угрозу"},
      ev=[("banned", "political", 2025, None, "RSF was added to Russia's list of \"undesirable organisations\" on 14 August 2025")]),

    # ---------------- Vietnam ----------------
    A("Vietnam", "The Counter-Revolutionary Nature of the Vietnamese Communist Regime", "Vietnamese",
      [(1253, 59, 1139)], writer="Nguyen Van Dai", tr={"English": [(1251, 59, 1137)]}),
    A("Vietnam", "Multi-Party Democracy: The Key to Strengthening the National Economy", "Vietnamese",
      [(1253, 59, 1137)], writer="Nguyen Van Dai", tr={"English": [(1251, 59, 1139)]}),
    A("Vietnam", "Hồ Chí Minh có nên được sinh ra?", "Vietnamese", [(1260, 59, 1135)], writer="Nguyen Van Dai"),
    A("Vietnam", "Đảng cộng sản Việt Nam 90 tuổi vẫn còn là con nít", "Vietnamese", [(1260, 59, 1138)], writer="Nguyen Van Dai"),
    A("Vietnam", "Thủ tướng Nguyễn Xuân Phúc mắc bệnh hoang tưởng Paraphrenia", "Vietnamese", [(1260, 59, 1141)], writer="Nguyen Van Dai"),

    # ---------------- Saudi Arabia ----------------
    A("Saudi Arabia", "Saudi Arabia Wasn't Always This Repressive. Now It's Unbearable.", "English",
      [(1376, 64, 977)], writer="Jamal Khashoggi", outlet="The Washington Post", year=2017),
    A("Saudi Arabia", "Saudi Arabia's Crown Prince Already Controlled the Nation's Media. Now He's Squeezing It Even Further.", "English",
      [(1376, 64, 983)], writer="Jamal Khashoggi", outlet="The Washington Post", year=2018),
    A("Saudi Arabia", "By Blaming 1979 for Saudi Arabia's Problems, the Crown Prince Is Peddling Revisionist History", "English",
      [(1376, 64, 975)], writer="Jamal Khashoggi", outlet="The Washington Post", year=2018),
    A("Saudi Arabia", "Saudi Arabia's Reformers Now Face a Terrible Choice", "English",
      [(1376, 64, 981)], writer="Jamal Khashoggi", outlet="The Washington Post", year=2018),

    # ---------------- Iran ----------------
    A("Iran", "Iran's Wonderland: Lies, Hypocrisy, and Paradoxes", "English",
      [(1460, 48, 1414)], writer="Behrouz Turani", outlet="Iran International", year=2022),
    A("Iran", "Iran on Verge of \"Renaissance\" and Its Women Need Support", "English",
      [(1463, 48, 1411)], writer="Lawdan Bazargan", outlet="Iran International", year=2022),
    A("Iran", "Chemical Attacks on Girls' Schools in Iran Go Unpunished", "English",
      [(1466, 48, 1414)], writer="Maryam Sinaee", outlet="Iran International", year=2023),
    # this single book holds the English translation followed by the Persian original
    A("Iran", "In the Name of the Pen", "Persian",
      [(1463, 48, 1417)], writer="Elaheh Mohammadi", year=2025, tr={"English": "split"}),

    # ---------------- Eritrea ----------------
    A("Eritrea", "Collaboration Is Vital in Order to Combat HIV/AIDS", "Tigrinya", [], writer="Dawit Isaak", outlet="Setit", year=2001,
      tr={"English": [(1459, 10, 1793)], "Swedish": [(1465, 10, 1793)]},
      titles={"Swedish": "Vi måste mobilisera för att rädda liv"},
      summary="Isaak contrasts Uganda, which brought its HIV/AIDS epidemic under control through relentless public campaigns, with Eritrea, "
              "where infection rates grew after a 1992 recommendation for premarital HIV testing was ignored. He urges the government, "
              "just emerging from the border war with Ethiopia, to mobilize citizens at home and in the diaspora, buy affordable drugs "
              "from countries like India, and start open conversations about HIV within families."),
    A("Eritrea", "How Is the Land Dispute Between Shignora and Beit-Gebru Going to Be Settled?", "Tigrinya", [], writer="Dawit Isaak", outlet="Setit", year=2001,
      tr={"English": [(1461, 10, 1793)], "Swedish": [(1467, 10, 1793)]},
      titles={"Swedish": "Tvisten mellan byarna Shignara och Bet-Gebru"},
      summary="A serialized investigation into a dispute over about 100 hectares of farmland between the village of Shignora, whose "
              "farming had been banned, and neighboring Beit-Gebru. Isaak interviews village elders, representatives of both sides and "
              "the mediators appointed by the Anseba regional administration, traces the land's history under colonial and Ethiopian "
              "rule, and calls on the government to settle the case quickly."),

    # ---------------- Mexico ----------------
    A("Mexico", "Entre Surcos", "Spanish", [(1710, 61, 1136)], writer="Javier Valdez Cárdenas", outlet="Ríodoce", year=2014,
      tr={"English": [(1710, 61, 1140)]}, titles={"English": "Between the Furrows"}),

    # ---------------- Egypt ----------------
    A("Egypt", "Looking into the Latest Acquisition of Egyptian Media Companies by General Intelligence", "English",
      [(1714, 59, 1307)], outlet="Mada Masr", year=2017),
    A("Egypt", "How You Will Be Affected by the New Cybercrime Law: A Guide", "English",
      [(1713, 61, 1315)], outlet="Mada Masr", year=2018),
    A("Egypt", "Becoming \"Legal\": On Mada Masr's Decision to Apply for a License Under the New Media Law", "English",
      [(1714, 60, 1318)], outlet="Mada Masr", year=2018),
    A("Egypt", "A Presidential Directive to Freeze Parliament", "English",
      [(1714, 59, 1321)], outlet="Mada Masr", year=2019),
    A("Egypt", "Security Directives Instruct Media to Attack National Council for Human Rights", "English",
      [(1714, 60, 1310)], outlet="Mada Masr", year=2019),
    A("Egypt", "From Tora: Harry Potter in an Egyptian Prison", "English",
      [(1713, 61, 1313)], writer="Abdelrahman al-Gendy", outlet="Mada Masr"),
    A("Egypt", "Execution Country: How the Death Penalty Became Rampant in Egypt", "English",
      [(1719, 58, 1317), (1718, 58, 1317)], outlet="Mada Masr", year=2022),
    A("Egypt", "Not a Hunger Artist: Laila Soueif and the Silence of the State", "English",
      [(1717, 58, 1314)], writer="Sarah A. Rifky", outlet="Mada Masr", year=2025),
    A("Egypt", "Egyptian Workarounds: The State Too Has Its Own Tricks", "Arabic", [], writer="Ammar Ali Hassan", outlet="Al Manassa", year=2025,
      tr={"English": [(1718, 58, 1311)]},
      summary="Hassan catalogs the tactics the Egyptian state uses to get around its own citizens: announcing price hikes and harsh laws "
              "while the public is distracted by football, overwhelming people with manufactured controversies, \"recycling\" "
              "detainees through new cases so they are never released, rebranding prisons as rehabilitation centers, and staging "
              "elections whose outcomes are engineered in advance."),

    # ---------------- Brazil ----------------
    A("Brazil", "As manobras por trás das mudanças no COAF", "Portuguese",
      [(1927, 53, 1554)], writer="Luis Nassif", outlet="GGN (Jornal GGN)", year=2020, tr={"English": [(1897, 53, 1558)]},
      titles={"English": "The Manoeuvres Behind the Changes at COAF"}),
    A("Brazil", "Xadrez da grande jogada do BTG com a Zona Azul", "Portuguese",
      [(1929, 53, 1561)], writer="Luis Nassif", outlet="GGN (Jornal GGN)", year=2019, tr={"English": [(1897, 53, 1564)]}, ev=["BTG"],
      titles={"English": "The Game of Chess Involving BTG and the Zona Azul Parking Meter System"}),
    A("Brazil", "Mais uma compra de banco de dados públicos tendo por trás o BTG", "Portuguese",
      [(1929, 53, 1563)], writer="Luis Nassif", outlet="GGN (Jornal GGN)", year=2019, ev=["BTG"]),
    A("Brazil", "Quanto ganha o BTG com os aposentados no Chile e o fim do discurso do Banco Mundial", "Portuguese",
      [(1928, 53, 1556)], writer="Patricia Faermann", outlet="GGN (Jornal GGN)", tr={"English": [(1897, 53, 1562)]}, ev=["BTG"],
      titles={"English": "How Much BTG Is Earning from Pensioners in Chile and the End of the World Bank's Discourse"}),
    A("Brazil", "O silêncio geral em relação ao BTG e à licitação da Zona Azul", "Portuguese",
      [(1929, 53, 1559)], writer="Luis Nassif", outlet="GGN (Jornal GGN)", year=2020, tr={"English": [(1897, 53, 1560)]}, ev=["BTG"],
      titles={"English": "The General Silence with Regard to BTG and the Zona Azul Tender"}),
    A("Brazil", "Candidato de Manaus conta com o hospital da família, Covid e Judiciário para subir nas pesquisas", "Portuguese",
      [(1928, 53, 1566)], writer="Nayara Felizardo", outlet="The Intercept Brasil", year=2020, tr={"English": [(1898, 53, 1566)]},
      titles={"English": "Candidate from Manaus Takes Advantage of His Family's Hospital, Covid-19 and the Judiciary to Boost His Ratings in the Polls"},
      ev=[("removed", "political", 2020, 2020, "A judge forced The Intercept Brasil to delete this report two days after publication; it was republished with legal advice")]),
    A("Brazil", "Uma reportagem do Intercept foi censurada e nós descobrimos o motivo", "Portuguese",
      [(1927, 53, 1568)], writer="Nayara Felizardo", outlet="The Intercept Brasil", year=2020, tr={"English": [(1898, 53, 1556)]},
      titles={"English": "An Intercept Report Was Censored and We Found Out Why"}),

    # ---------------- United States ----------------
    A("United States", "Stephen Colbert and James Talarico Interview Transcript", "English",
      [(1544, 60, 976)], outlet="CBS", year=2026,
      ev=[("removed", "political", 2026, None, "Not aired on broadcast television; released only on YouTube")]),
    A("United States", "Interactive Timeline of January 6", "English", [(1548, 60, 976), (1549, 60, 976)]),
    A("United States", "How an AM Radio Station in California Weathered the Trump Administration's Assault on Media", "English",
      [(1551, 60, 976)], writer="Byron Tau", outlet="The Associated Press", year=2025),
    A("United States", "Brendan Carr Admits His FCC Is Trump's Journalism Police", "English",
      [(1553, 60, 976)], writer="Seth Stern", outlet="The Guardian", year=2025),
    A("United States", "A \"Massive Failure\" in Kansas: Two Years Since the Marion County Record Raid", "English",
      [(1555, 60, 976)], writer="Seth Stern", outlet="Freedom of the Press Foundation", year=2025),
    A("United States", "UCF Students Create Memorial to Honor Slain TV Journalist Dylan Lyons", "English",
      [(1557, 60, 976)], writer="James Tutten", outlet="WFTV", year=2023),
    A("United States", "USA: RSF Decries Trump Administration's Illegal USAGM Firings", "English",
      [(1559, 60, 976)], outlet="Reporters Without Borders", year=2025),
    A("United States", "60 Minutes CECOT Transcript", "English",
      [(1546, 60, 976)], writer="Sharyn Alfonsi", outlet="CBS", year=2025,
      ev=[("removed", "political", 2025, None, "Segment pulled from broadcast by CBS News")]),
    A("United States", "USA: RSF Condemns Wave of Violence Against Journalists Covering Los Angeles Protests", "English",
      [(1558, 60, 982)], outlet="Reporters Without Borders", year=2025),
    A("United States", "FCC Launches Media Investigations, Reinstates Complaints", "English",
      [(1556, 60, 982)], writer="Liam Scott", outlet="VOA News", year=2025),
    A("United States", "Trump Again Calls for FCC to Revoke ABC and NBC Licenses", "English",
      [(1554, 60, 982)], writer="David Folkenflik", outlet="NPR", year=2025),
    A("United States", "FCC Chairman Carr Moves to Weaponize Agency Against Public Media", "English",
      [(1552, 60, 982)], writer="Shiva Stella", outlet="Public Knowledge", year=2025),
    A("United States", "Trump's Media and Defamation Lawsuits This Year Tie Record", "English",
      [(1550, 60, 982)], writer="Kerry Flynn", outlet="Axios", year=2025),
    A("United States", "Executive Watch: Trump's Weaponization of Civil Lawsuits", "English",
      [(1548, 60, 982), (1547, 60, 982)], writer="Ronald K. L. Collins", outlet="Foundation for Individual Rights and Expression", year=2025),
    A("United States", "The Associated Press, Banned from White House Press Pool, Renews Request to Court for Reinstatement", "English",
      [(1545, 60, 982)], writer="David Bauder", outlet="The Associated Press", year=2025),
    A("United States", "Family of Detained Georgia Journalist Mario Guevara Hopes Petition Can Help Bring Him Home", "English",
      [(1543, 60, 982)], writer="Emily Wu Pearson", outlet="WABE", year=2025),
    A("United States", "U.S. Sea Level Change: Rising Seas, Changing Coasts", "English",
      [(1548, 35, 977), (1549, 35, 977), (1550, 35, 977), (1552, 35, 977), (1553, 35, 977), (1554, 35, 977)],
      outlet="U.S. Global Change Research Program",
      ev=[("removed", "political", 2025, None, "Federal climate website taken offline; preserved from an archived copy")]),
    A("United States", "The Cartoon The Washington Post Would Not Publish", "English",
      [(1551, 61, 1045)], writer="Ann Telnaes", outlet="The Washington Post", year=2025,
      ev=[("removed", "political", 2025, None, "Editorial leadership refused to publish the cartoon; Telnaes resigned")]),
]

# Mexico room: RSF memorials for 12 murdered journalists (book position, name, year killed)
MEXICO_MEMORIALS = [
    ((1745, 63, 1117), "Javier Valdez Cárdenas", 2017),
    ((1722, 63, 1117), "Miroslava Breach", 2017),
    ((1653, 63, 1127), "Rafael Murúa Manríquez", 2019),
    ((1723, 63, 1159), "Jesús Eugenio Ramos Rodríguez", 2019),
    ((1653, 63, 1150), "Santiago Barroso", 2019),
    ((1674, 63, 1117), "Telésforo Santiago Enríquez", 2019),
    ((1767, 63, 1149), "Francisco Romero Díaz", 2019),
    ((1767, 63, 1126), "Norma Sarabia Garduza", 2019),
    ((1697, 63, 1117), "Rogelio Barragán Pérez", 2019),
    ((1698, 63, 1159), "Jorge Celestino Ruíz Vázquez", 2019),
    ((1675, 63, 1159), "Nevith Condés Jaramillo", 2019),
    ((1746, 63, 1159), "Omar Iván Camacho Mascareño", 2019),
]

# GGN articles covered by the 2020 court order (shared event, referenced as "BTG" above)
BTG_EVENT = ("removed", "political", 2020, 2022,
             "A Rio de Janeiro judge ordered Nassif and Faermann to take down 11 articles about BTG Pactual; "
             "Brazil's Supreme Court definitively allowed their republication in 2022")

# RSF's introduction book for each wing (position, room)
ROOM_INTROS = [
    ((1039, 53, 1561), "Belarus"), ((1216, 61, 1278), "Russia"), ((1216, 61, 1174), "Vietnam"),
    ((1411, 61, 979), "Saudi Arabia"), ((1463, 56, 1392), "Iran"), ((1463, 10, 1773), "Eritrea"),
    ((1515, 61, 979), "United States"), ((1710, 61, 1174), "Mexico"), ((1710, 61, 1278), "Egypt"),
    ((1887, 53, 1561), "Brazil"),
]

# Country reports written by players in the COVID-19 room, without a rank header
EXTRA_REPORTS = [((1463, 216, 1318), "Uganda"), ((1527, 189, 1298), "Hungary"), ((1565, 158, 1236), "Uruguay")]

# Original-language info for every language used above: (family, script)
LANGUAGES = {
    "English": ("Indo-European", "Latin"), "Russian": ("Indo-European", "Cyrillic"),
    "Belarusian": ("Indo-European", "Cyrillic"), "Vietnamese": ("Austroasiatic", "Latin"),
    "Persian": ("Indo-European", "Arabic"), "Tigrinya": ("Afroasiatic", "Ge'ez"),
    "Swedish": ("Indo-European", "Latin"), "Spanish": ("Indo-European", "Latin"),
    "Arabic": ("Afroasiatic", "Arabic"), "Portuguese": ("Indo-European", "Latin"),
}
