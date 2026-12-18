from voice_core import *


def topic(t):
    for k, p in [
        (
            "Mobile & games",
            r"android|flutter|swift|ios\b|unity|game dev|react native|kotlin",
        ),
        (
            "Databases",
            r"sql|redis|database|mongo|indexes|indexing|query|cassandra|dynamo",
        ),
        (
            "Cloud & operations",
            r"kubernetes|k8s|deploy|cloud|aws|docker|linux|azure|infra|serverless|devops|terraform|monitoring|grafana",
        ),
        (
            "Web & design",
            r"frontend|react|angular|web |html|css|javascript|node.?js|typescript|next.?js|tailwind|figma|ui/ux|vue",
        ),
        (
            "Testing & tools",
            r"test|git\b|github|editor|debug|vscode|automation|cli\b|selenium|refactor",
        ),
        (
            "Systems & algorithms",
            r"distributed|memory|rust\b|thread|concurr|algorith|network|compiler|golang|tcp|operating systems|data structure|c\+\+|design pattern|system design",
        ),
        (
            "Data & AI",
            r"\bai\b|llm|machine learning|neural|data science|python|pandas|model|gpt|deep learning",
        ),
        (
            "Backend & APIs",
            r"backend|java|api\b|spring |service|kafka|grpc|django|server|express|graphql|socket|\.net",
        ),
    ]:
        if re.search(p, t, re.I):
            return k
    return "Software & engineering"


def split(channel):
    return "evaluation" if int(sha(channel)[:8], 16) % 20 == 0 else "train"


import yt_dlp, gzip

deny = r"(?i)\b(hack(?:er|ing)?|exploit\w*|malware|weapon\w*|cryptanalysis|offensive|penetration|vulnerabilit\w*|attack\w*|cryptograph\w*|reverse engineering|bacteria|pathogens?|cancer|genetics?|molecular|genome|medical|bio\w*|viruses|chemistry|dna|nuclear|toxin|bombs?|lightning talks?|opening remarks|key signing|closing remarks|sponsor\w*|announcements?|welcome|introduction to the course)\b"
channels = [
    ("Arpit Bhayani", "channel/UC_b1GUJv_2QiMP4BxC9-Dxg", "https://arpitbhayani.me/"),
    (
        "Hitesh Choudhary",
        "channel/UCXgGY0wkgOzynnHvSEVmE3A",
        "https://www.youtube.com/watch?v=yUk5PpcFtfM",
    ),
    (
        "Kunal Kushwaha",
        "channel/UCBGOUQHNNtNGcGzVq5rIXjw",
        "https://www.freecodecamp.org/news/",
    ),
    (
        "RoadsideCoder",
        "channel/UCIPZVAwDGa-A4ZJxCBvXRuQ",
        "https://www.youtube.com/channel/UCIPZVAwDGa-A4ZJxCBvXRuQ",
    ),
    (
        "JsCafe",
        "channel/UCBze3Ba40cbK6TOmuv-q9eA",
        "https://www.youtube.com/channel/UCBze3Ba40cbK6TOmuv-q9eA",
    ),
    ("The Geek Narrator", "@TheGeekNarrator", "https://www.thegeeknarrator.com/"),
    ("Telusko", "@Telusko", "https://telusko.com/"),
    ("Krish Naik", "@krishnaik06", "https://www.youtube.com/watch?v=IdX-4Se0F-Q"),
    ("Akshay Saini", "@akshaymarch7", "https://namastedev.com/"),
    ("Piyush Garg", "@piyushgargdev", "https://www.piyushgarg.dev/"),
    ("Codevolution", "@Codevolution", "https://www.youtube.com/@Codevolution"),
    ("Chirag Goel", "@engineerchirag", "https://www.youtube.com/@engineerchirag"),
    ("Sanket Singh", "@sanketsingh24", "https://www.youtube.com/@sanketsingh24"),
    ("WeMakeDevs", "@WeMakeDevs", "https://wemakedevs.org/"),
    ("Scaler", "@SCALER", "https://www.scaler.com/"),
    ("Harkirat Singh", "@harkirat1", "https://www.youtube.com/@harkirat1"),
    ("Tech Primers", "@TechPrimers", "https://www.youtube.com/@TechPrimers"),
    ("Rachit Jain", "@rachitjain", "https://www.youtube.com/@rachitjain"),
    (
        "Akhil Sharma",
        "channel/UCgMjDy6Y7WISZ529S4VyXUg",
        "https://www.youtube.com/@AkhilSharmaTech",
    ),
    (
        "Java Techie",
        "channel/UCORuRdpN2QTCKnsuEaeK-kQ",
        "https://www.youtube.com/channel/UCORuRdpN2QTCKnsuEaeK-kQ",
    ),
    ("Java Guides", "@JavaGuides", "https://github.com/RameshMF"),
    ("Daily Code Buffer", "@DailyCodeBuffer", "https://www.dailycodebuffer.in/"),
    (
        "Abhishek Veeramalla",
        "channel/UCnnQ3ybuyFdzvgv2Ky5jnAA",
        "https://www.youtube.com/@AbhishekVeeramalla",
    ),
    (
        "Mehul Mohan",
        "channel/UCJUmE61LxhbhudzUugHL2wQ",
        "https://www.youtube.com/@mehulmpt",
    ),
]


class Quiet:
    def debug(self, s):
        pass

    def warning(self, s):
        pass

    def error(self, s):
        pass


params = dict(
    quiet=True,
    no_warnings=True,
    logger=Quiet(),
    socket_timeout=14,
    retries=0,
    extractor_retries=0,
    fragment_retries=0,
    skip_unavailable_fragments=False,
    noplaylist=True,
    cachedir=False,
)
unsafe = re.compile(
    deny
    + r"|[\u0900-\u0dff]|(?i:\bhindi\b|hinglish|हिन्दी|tamil|bangla|telugu|marathi|malayalam|kannada|bengali|urdu|in india in hindi|bhojpuri|cyber|pentest|sql injection|hacking|hacktober|remote execution|metasploit|security|phishing|osint|weapon|payload|backdoor|capture the flag|vulnerab|exploit|analysing malware|malicious|shellcode|keylogger|xss|explosion|rifle|firearm|brute force|gene\b|protein|vaccine|virology|covid|pharma|infection|biology|medical|disease|security|bypass|spyware|antivirus|password|scraping|bot detection|botnet|reconnaissance|hackathon results|network scanning|torrent|malware|reverse engineering|crack password)"
)


def track(doc, langs=("en",)):
    if (
        doc.get("is_live")
        or doc.get("availability") != "public"
        or doc.get("age_limit", 0) > 0
        or doc.get("has_drm")
    ):
        return
    f = [
        a
        for a in doc.get("formats", [])
        if a.get("vcodec") == "none" and a.get("acodec") not in (None, "none")
    ]
    orig = [a for a in f if "original" in str(a.get("format_note", "")).lower()]
    if any(not str(a.get("language")).startswith(langs) for a in orig):
        return
    audio = [
        a
        for a in orig or f
        if a["ext"] == "m4a"
        and a.get("protocol") == "https"
        and not a.get("has_drm")
        and str(a.get("language")).startswith(langs)
        and "dub" not in str(a.get("format_note", "")).lower()
    ]
    if not audio:
        return
    if not orig and (
        any(not str(a.get("language")).startswith(langs) for a in f)
        or not str(doc.get("language")).startswith(langs)
    ):
        return
    return max(audio, key=lambda a: a.get("abr") or 0)


lists = [
    ("Think School", "ThinkSchool", "Business & economics"),
    ("Backstage With Millionaires", "BackstageWithMillionaires", "Startups & products"),
    ("The Hindu", "thehindu", "General knowledge"),
    ("Zerodha Varsity", "varsitybyzerodha", "Money & markets"),
    ("NPTEL", "nptelhrd", "Engineering & science"),
    ("The Indian Express", "indianexpress", "General knowledge"),
    ("Business Standard", "BusinessStandard", "Business & economics"),
    ("Mint", "livemint", "Money & markets"),
    ("YourStory", "yourstory", "Startups & products"),
    ("Chai Bisket", "chaibisket", "Culture & everyday life"),
    ("GadgetByte India", "GadgetByteIndia", "Consumer technology"),
    ("Beebom", "beebomco", "Consumer technology"),
    ("Geekyranjit", "geekyranjit", "Consumer technology"),
    ("India in Pixels", "indiainpixels", "Maps & culture"),
    ("The Better India", "thebetterindia", "People & environment"),
    ("India Today", "indiatoday", "General knowledge"),
    ("Gaurav Sen", "gkcs", "Systems & algorithms"),
    ("CodeWithHarry", "CodeWithHarry", "coding"),
    ("freeCodeCamp India", "freecodecampindia", "coding"),
    ("GDG New Delhi", "GDGNewDelhi", "coding"),
    ("Hasgeek", "Hasgeek", "coding"),
    ("PyCon India", "PyConIndia", "coding"),
    ("Selenium Conference India", "SeleniumConference", "Testing & tools"),
    ("FOSS United", "FOSSUnited", "coding"),
    ("Namma Flutter", "FlutterBangalore", "Mobile & games"),
    ("Design Pilot", "DesignPilot", "Design & creative work"),
    ("The Urban Guide", "TheUrbanGuide", "Culture & everyday life"),
    ("DriveSpark", "drivespark", "Vehicles & transport"),
    ("PowerDrift", "powerdrift", "Vehicles & transport"),
    ("Autocar India", "autocarindia1", "Vehicles & transport"),
    ("Down To Earth", "downtoearth", "People & environment"),
    ("Economic Times", "TheEconomicTimes", "Business & economics"),
    ("The Print", "ThePrintIndia", "General knowledge"),
    ("NASSCOM", "nasscom", "Startups & products"),
    ("ISRO", "ISROOfficial", "Engineering & science"),
]
skip = re.compile(
    r"(?i)\b(?:trailer|teaser|shorts|unboxing|sponsored|promo|breaking|live updates?|elections?|war|gun|kill|crash|terror|missile|violence|murder|protest|police|court|army|strike|conflict|scam|scandal|cricket live|highlights|debate|hindi|telugu|bengali|tamil|kannada|marathi|malayalam|urdu|dubbed|reaction|compilation|giveaway|sale|enroll|coupon|playlist|exam|course launch|placement)\b"
)


def key(s):
    return re.sub("[^a-z0-9]", "", s.casefold())


def eligible(t):
    return not skip.search(t) and not unsafe.search(t)


def add(d, x):
    uid = x["yt"]
    ch = x["channel_id"]
    if (
        not re.fullmatch("[a-zA-Z0-9_-]{11}", uid or "")
        or not ch
        or not eligible(x["title"])
    ):
        return

    t = x["kind"] if x["kind"] != "coding" else topic(x["title"])
    d.execute(
        "insert or ignore into sources(yt,creator,channel,title,topic,origin,split,state,secs,added) values(?,?,?,?,?,'India new',?,'candidate',?,?)",
        (uid, x["series"], ch, x["title"], t, split(ch), x["expected"], time.time()),
    )


def discover():
    d = db()
    d.execute("create table if not exists scans(channel primary key,page,updated)")
    seeds = [(n, "@" + h, t) for n, h, t in lists] + [
        (n, h, "coding") for n, h, _ in channels
    ]
    for label, h, kind in seeds:
        if hold():
            return
        last = d.execute(
            "select page,updated from scans where channel=?", (h,)
        ).fetchone()
        if last and last[0] == 0 and time.time() - last[1] < 6 * 3600:
            continue
        page = last[0] if last else 0
        try:
            with yt_dlp.YoutubeDL(
                dict(
                    params,
                    extract_flat=True,
                    playliststart=page * 90 + 1,
                    playlistend=(page + 1) * 90,
                )
            ) as client:
                z = client.extract_info(
                    "https://www.youtube.com/" + h + "/videos", download=False
                )
            actual = (
                z.get("channel")
                or z.get("uploader")
                or z["title"].split(" - Videos")[0]
            )
            if (
                h.startswith("@")
                and key(label) not in key(actual)
                and key(actual) not in key(label)
                and key(h) != key(actual)
            ):
                event("Verify channel", label + " / " + actual)
                d.execute(
                    "insert or replace into scans values(?,0,?)", (h, time.time())
                )
                continue
            for x in z["entries"]:
                dur = x.get("duration") or 0
                if (
                    dur < 150
                    or dur > 10800
                    or x.get("live_status") in ("is_live", "is_upcoming")
                ):
                    continue
                add(
                    d,
                    dict(
                        yt=x.get("id"),
                        title=x.get("title") or "",
                        channel_id=z.get("channel_id"),
                        expected=dur,
                        series=actual,
                        kind=kind,
                    ),
                )
            d.execute(
                "insert or replace into scans values(?,?,?)",
                (h, page + 1 if len(z["entries"]) >= 90 else 0, time.time()),
            )
            beat("Discovery", actual)
        except Exception as e:
            event("Channel", label + " " + type(e).__name__)
            d.execute(
                "insert or replace into scans values(?,?,?)", (h, page, time.time())
            )
        time.sleep(1.4)
