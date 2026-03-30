# Bat Mitzvah Photography Leads Agent — Flow Diagrams

## 1. System Overview

```mermaid
flowchart TD
    User(["👤 משתמש"])

    subgraph UI["ממשק משתמש"]
        Streamlit["🌐 Streamlit\napp.py\nlocalhost:8501"]
        CLI["💻 CLI\nscripts/run_once.py"]
    end

    subgraph Agent["🤖 LangGraph Agent"]
        Graph["StateGraph\n8 Nodes"]
    end

    subgraph APIs["🔌 External APIs"]
        Tavily["Tavily Search\nעברית + אנגלית"]
        SerpAPI["SerpAPI\nGoogle fallback"]
        Claude["Claude claude-sonnet-4-6\nAnthropic"]
        Playwright["Playwright + Stealth\nפורומים ישראליים"]
    end

    subgraph Storage["💾 אחסון"]
        SQLite[("SQLite\nleads.db")]
        ChromaDB[("ChromaDB\nEmbeddings")]
        CheckpointDB[("SQLite\ncheckpoints.db")]
        ScrapeFiles["📁 data/scrapes/\nHTML files"]
    end

    subgraph Export["📤 ייצוא"]
        CSV["CSV\nUTF-8 BOM\nלאקסל"]
        JSON["JSON\nלCRM / API"]
    end

    User -->|"הרץ סוכן\nהגדר יעד + עיר"| UI
    Streamlit --> Agent
    CLI --> Agent
    Agent -->|"חיפוש"| Tavily
    Agent -->|"fallback"| SerpAPI
    Agent -->|"מיצוי + תכנון"| Claude
    Agent -->|"סריקה עמוקה"| Playwright
    Agent -->|"שמור לידים"| SQLite
    Agent -->|"embeddings"| ChromaDB
    Agent -->|"checkpoint"| CheckpointDB
    Playwright -->|"HTML"| ScrapeFiles
    SQLite -->|"ייצוא"| CSV
    SQLite -->|"ייצוא"| JSON
    CSV --> User
    JSON --> User
    Streamlit -->|"קרא לידים"| SQLite
```

---

## 2. Agent Graph — Plan-and-Execute Loop

```mermaid
flowchart TD
    START(["▶ START"])
    END_NODE(["⏹ END"])

    subgraph Loop["🔄 Plan-Execute Loop (max 3 iterations)"]
        direction TB

        PlanQueries["📝 plan_queries\nClaude מייצר 20 שאילתות\nעברית + אנגלית\n6 קטגוריות"]

        BatchSearch["🔍 batch_search\nTavily async × 20\n+ SerpAPI fallback\nasyncio.Semaphore(5)"]

        ChunkFilter["✂️ chunk_filter\nMAP: סינון chunks\nרלוונטיים בלבד\nחוסך ~80% tokens"]

        DeepScrape["🕷️ deep_scrape\nPlaywright + Stealth\nפורומים ישראליים בלבד\nשומר paths לא HTML"]

        ExtractLeads["🧠 extract_leads\nClaude structured output\nLeadBatch\nNegative Examples"]

        ScoreDedup["⚖️ score_and_deduplicate\nשלב 1: Phone anchor +972\nשלב 2: Content hash SHA256\nשלב 3: ChromaDB cosine ≥0.85"]

        PersistLeads["💾 persist_leads\nSQLAlchemy upsert\nChromaDB embeddings"]

        Reflect["🪞 reflect\nClaude מעריך:\nמספיק לידים?"]
    end

    HumanReview["👤 human_review\nאישור ידני\noptional interrupt"]

    Export["📤 export\nCSV + JSON"]

    START --> PlanQueries
    PlanQueries --> BatchSearch
    BatchSearch --> ChunkFilter
    ChunkFilter --> DeepScrape
    DeepScrape --> ExtractLeads
    ExtractLeads --> ScoreDedup
    ScoreDedup --> PersistLeads
    PersistLeads --> Reflect

    Reflect -->|"need_more\niteration < max AND\npersisted < target"| PlanQueries
    Reflect -->|"done"| HumanReview
    HumanReview -->|"אושר / אוטומטי"| Export
    Export --> END_NODE

    style Loop fill:#f0f7ff,stroke:#0068c9,stroke-width:2px
    style PlanQueries fill:#e8f4fd,stroke:#0068c9
    style ExtractLeads fill:#e8f4fd,stroke:#0068c9
    style Reflect fill:#e8f4fd,stroke:#0068c9
    style ScoreDedup fill:#fff3e0,stroke:#ff9800
    style HumanReview fill:#fce4ec,stroke:#e91e63,stroke-dasharray: 5 5
```

---

## 3. Deduplication Pipeline

```mermaid
flowchart LR
    Lead(["ליד חדש"])

    PhoneCheck{"שלב 1\nPhone anchor\n+972XXXXXXXXX\nSQL UNIQUE"}
    HashCheck{"שלב 2\nContent hash\nSHA256\nSQL UNIQUE"}
    EmbedCheck{"שלב 3\nChromaDB\ncosine ≥ 0.85"}

    Duplicate(["🚫 Duplicate\nדלג"])
    Score(["✅ Score & Save"])

    Lead --> PhoneCheck
    PhoneCheck -->|"קיים"| Duplicate
    PhoneCheck -->|"חדש"| HashCheck
    HashCheck -->|"קיים"| Duplicate
    HashCheck -->|"חדש"| EmbedCheck
    EmbedCheck -->|"דומה סמנטית"| Duplicate
    EmbedCheck -->|"ייחודי"| Score

    style Duplicate fill:#ffebee,stroke:#f44336
    style Score fill:#e8f5e9,stroke:#4caf50
```

---

## 4. Query Categories — 6 קטגוריות שאילתות

```mermaid
mindmap
    root(("🔍 שאילתות\nחיפוש"))
        direct_hebrew("📢 direct_hebrew\nביקוש ישיר")
            מחפשת צלם לבת מצווה תל אביב
            מי ממליץ על צלם לבת מצווה
        forum("🏛️ forum\nפורומים ישראליים")
            site:ynet.co.il צלם בת מצווה
            site:walla.co.il המלצה צלם
            site:baby-center.co.il
        social("📱 social\nרשתות חברתיות")
            site:facebook.com צלם לבת מצווה
            bat mitzvah photographer Israel
        temporal("📅 temporal\nתאריכים")
            בת מצווה צלם 2025 המלצה
            after:2024-01-01 bat mitzvah
        adjacent("🏛️ adjacent\nספקים סמוכים")
            אולם לבת מצווה 2025 צלם
            הפקת בת מצווה צלם המלצה
        hot_leads("🔥 hot_leads\nכוונה מוקדמת")
            שמלת בת מצווה 2025
            מועדון בת מצווה
            chat.whatsapp.com בת מצווה
```

---

## 5. Scoring Algorithm

```mermaid
flowchart TD
    Lead(["ליד"])

    Phone{"טלפון\n+972?"}
    Email{"אימייל?"}
    FB{"Facebook URL?"}

    DateSpec{"תאריך\nספציפי\nשנה מלאה?"}
    DateVague{"תאריך\nמשוער?"}

    LocationMajor{"עיר\nגדולה?"}
    LocationOther{"עיר\nאחרת?"}

    Trust["+ Source Trust\nynet/walla: +10\nfacebook: +5"]
    Confidence["× confidence\n(LLM 0–1)"]
    Recency{"גיל > 90\nיום?"}
    Penalty["× 0.6\nעונש ישן"]

    Final(["ניקוד סופי\nmin 30 לשמירה"])

    Lead --> Phone
    Phone -->|"+40"| DateSpec
    Phone -->|"לא"| Email
    Email -->|"+30"| DateSpec
    Email -->|"לא"| FB
    FB -->|"+15"| DateSpec
    FB -->|"לא"| DateSpec

    DateSpec -->|"+30"| LocationMajor
    DateSpec -->|"לא"| DateVague
    DateVague -->|"+15"| LocationMajor

    LocationMajor -->|"+20"| Trust
    LocationMajor -->|"לא"| LocationOther
    LocationOther -->|"+10"| Trust

    Trust --> Confidence
    Confidence --> Recency
    Recency -->|"כן"| Penalty
    Recency -->|"לא"| Final
    Penalty --> Final

    style Final fill:#e8f5e9,stroke:#4caf50,stroke-width:2px
    style Penalty fill:#ffebee,stroke:#f44336
```
