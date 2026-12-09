"""Themes for the long-form devotional slideshow videos.

layout "words"  -> full-frame art + one big serif word that changes (like "He is with You": FAITH / SURRENDER / DESTINY)
layout "framed" -> art in a centred panel over a blurred, tiled background + corner text (like "11:11")
"""
import os

WIDTH, HEIGHT, FPS = 1280, 720, 30
DURATION = int(os.environ.get("VIDEO_SECONDS", "150"))      # target length of each video
SECONDS_PER_IMAGE = float(os.environ.get("SECONDS_PER_IMAGE", "5"))
CROSSFADE = 0.9

THEMES = [
    {
        "id": "krishna-faith", "layout": "words",
        "words": ["FAITH", "SURRENDER", "DESTINY"],
        "queries": ["Krishna painting", "Krishna Arjuna Mahabharata painting", "Vishnu painting",
                    "Radha Krishna painting", "Raja Ravi Varma Krishna", "Vishvarupa"],
        "title": "He is with you 🕉️ Krishna's message of Faith, Surrender & Destiny",
        "description": "If this found you today, it is not a coincidence. Breathe, trust, and let go. 🙏\n\nKrishna Bhakti | Bhagavad Gita | Divine Blessings",
        "tags": ["krishna", "bhakti", "bhagavad gita", "faith", "surrender", "hindu god", "divine message"],
    },
    {
        "id": "shiva-trust", "layout": "words",
        "words": ["TRUST", "SILENCE", "POWER"],
        "queries": ["Shiva painting", "Mahadev painting", "Shiva Parvati painting", "Nataraja", "Shiva lingam painting"],
        "title": "Mahadev is watching over you 🔱 Har Har Mahadev | Shiva Blessings",
        "description": "Om Namah Shivaya. Whatever you are carrying today, give it to Mahadev. 🔱\n\nShiva Bhakti | Divine Energy | Blessings",
        "tags": ["shiva", "mahadev", "om namah shivaya", "har har mahadev", "hindu god", "divine message"],
    },
    {
        "id": "lakshmi-1111", "layout": "framed", "corner_text": "11:11",
        "bg_queries": ["pink lotus flower"],
        "queries": ["Lakshmi painting", "Saraswati painting", "Durga painting", "Goddess Lakshmi lotus",
                    "Raja Ravi Varma Lakshmi", "Raja Ravi Varma Saraswati"],
        "title": "This is a sign that you're lucky ✨ 11:11 Goddess Lakshmi Blessings",
        "description": "Seeing 11:11? The Goddess is with you. Receive abundance, peace and good fortune. 🪷\n\nLakshmi Maa | Divine Feminine | Blessings",
        "tags": ["lakshmi", "11:11", "angel number", "goddess", "abundance", "hindu goddess", "divine message"],
    },
    {
        "id": "hanuman-strength", "layout": "words",
        "words": ["COURAGE", "DEVOTION", "STRENGTH"],
        "queries": ["Hanuman painting", "Ram Hanuman painting", "Ramayana painting", "Rama Sita painting"],
        "title": "Hanuman Ji is with you 🚩 Courage, Devotion & Strength | Jai Shri Ram",
        "description": "Jai Hanuman. When fear shows up, remember who walks beside you. 🙏\n\nHanuman Bhakti | Ramayana | Blessings",
        "tags": ["hanuman", "jai shri ram", "ramayana", "bhakti", "hindu god", "divine message"],
    },
    {
        "id": "ganesha-1111", "layout": "framed", "corner_text": "108",
        "bg_queries": ["marigold flowers", "pink lotus flower"],
        "queries": ["Ganesha painting", "Ganesh Raja Ravi Varma", "Vinayaka painting", "Ganapati art"],
        "title": "Ganesha is removing your obstacles 🐘 Watch till the end | Blessings",
        "description": "Om Gam Ganapataye Namah. A new beginning is on its way. 🪔\n\nGanesha | Blessings | New Beginnings",
        "tags": ["ganesha", "ganpati", "om gam ganapataye namah", "hindu god", "divine message"],
    },
]

STATE_FILE = "state/devotional_used.json"
MUSIC_DIR = "music/devotional"
