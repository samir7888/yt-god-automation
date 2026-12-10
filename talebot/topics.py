"""Topic agent: picks an unused mythology story (or asks Gemini for a new one when the list is used up)."""
import json, os, random
from . import llm

STATE = "state/used_topics.json"

TOPICS = [
    "Ravana's ten heads and the greatest boon he won from Brahma",
    "Kumbhakarna: the giant who slept for six months",
    "Hanuman burns Lanka: the full story",
    "Hanuman carries the Sanjeevani mountain",
    "Jatayu's last stand against Ravana",
    "Meghnad (Indrajit): the warrior who defeated Indra",
    "Karna: the greatest warrior who was cursed three times",
    "Abhimanyu and the Chakravyuh",
    "Ghatotkacha's night of destruction in the Kurukshetra war",
    "Bhishma's terrible vow and his bed of arrows",
    "Ashwatthama's curse: the immortal who still wanders",
    "Barbarika: the warrior who could end the war in one minute",
    "Eklavya: the archer who gave his thumb",
    "Arjuna wins the Pashupatastra from Shiva",
    "The churning of the ocean (Samudra Manthan)",
    "Goddess Durga vs the buffalo demon Mahishasura",
    "Shumbha and Nishumbha: the demons defeated by Kali",
    "Raktabeej: the demon whose every drop of blood made a new demon",
    "Bhasmasura: the demon who turned to ash by his own boon",
    "Andhaka: the blind demon who fought Shiva",
    "Tarakasura and the birth of Kartikeya",
    "Tripurasura: Shiva burns three flying cities with one arrow",
    "Jalandhara: the demon born from Shiva's rage",
    "Hiranyakashipu and Prahlada",
    "Narasimha: why Vishnu was neither man nor animal",
    "Vritrasura and Indra's Vajra made from sage Dadhichi's bones",
    "Garuda steals the nectar of immortality",
    "Sudarshana Chakra: the weapon that never misses",
    "Parashurama: the warrior sage who cleared the earth 21 times",
    "Parashurama vs Ganesha: the broken tusk",
    "Sati's sacrifice, Daksha's yagna and the birth of Virabhadra",
    "Shiva drinks the Halahala poison and becomes Neelkanth",
    "Ganga descends to earth: Bhagiratha's penance",
    "Narakasura defeated by Krishna and Satyabhama",
    "Krishna's childhood battles: Putana, Trinavarta, Aghasura",
    "Kaliya Naag: Krishna dances on the serpent",
    "Krishna lifts Govardhan hill",
    "Jarasandha: the king who could not be killed by splitting",
    "Duryodhana's thigh: Gandhari's gaze that made him nearly invincible",
    "Ram Setu: how the bridge to Lanka was built",
    "Angada's foot: the Vanara no demon could move",
    "Vali: the monkey king who took half the strength of his enemy",
    "Jambavan: the immortal bear who fought Krishna",
    "Sage Agastya drinks the ocean",
    "Vishwamitra vs Vasishtha: Kamadhenu and the Brahmarshi title",
    "Trishanku: the king stuck between heaven and earth",
    "Markandeya: the boy who defeated death",
    "Savitri and Satyavan: the woman who followed Yama",
    "Nachiketa and the secret of death",
    "Lakshmana's fourteen sleepless years and Urmila's sleep",
    "Kubera, Ravana and the Pushpaka Vimana",
    "Sage Kapila and the 60,000 sons of Sagara",
    "Matsya avatar and Manu's great flood",
    "Varaha avatar: Vishnu lifts the earth from Hiranyaksha",
    "Vamana and King Bali: the three steps",
    "Kalki: the last avatar of Vishnu",
    "Arjuna's exile and the story of Ulupi and Chitrangada",
    "Draupadi's swayamvar and the impossible archery test",
    "Shikhandi and Bhishma: the warrior he refused to fight",
    "Drona's death and the half-truth of Ashwatthama the elephant",
    "Kartikeya (Murugan) and the Vel that defeated Surapadman",
    "Ganesha and the story of his broken tusk writing the Mahabharata",
    # curiosity formats that get clicked: rankings, versus, mysteries, "which one is strongest"
    "Ranking the 10 avatars of Vishnu: which avatar was truly the most powerful?",
    "Hanuman vs Bhima: the day Hanuman blocked Bhima's path with his tail",
    "Karna vs Arjuna: who was really the greater archer according to the epics?",
    "Ravana held under Vali's arm: the day the ten-headed king was humbled",
    "The 5 divine weapons of the epics: Brahmastra, Pashupatastra, Narayanastra, Vajra and Sudarshana ranked",
    "Who was the strongest warrior in the whole Mahabharata?",
    "The 7 immortals (Chiranjeevi) who are still alive according to the Puranas",
    "Why Shiva wears the crescent moon: the curse of Daksha on Chandra",
    "The 3 boons Ravana asked for, and the one mistake that destroyed him",
    "Bhima vs Jarasandha: the 27-day wrestling match",
    "Arjuna vs Karna: the battle where the chariot wheel sank",
    "Which Hindu god has the most powerful weapon?",
    "Mahishasura's boon: why only a woman could defeat him",
    "Indra's 5 biggest defeats: the king of gods who lost his throne",
    "Brahma's 5th head: why Shiva cut it and why Brahma is rarely worshipped",
    "The mystery of Dwarka: the golden city of Krishna that sank into the sea",
    "Lakshmana Rekha: what really happened according to the Ramayana",
    "Ashwatthama vs the Pandavas: the night raid and the Brahmashira weapon",
    "The 10 heads of Ravana: what each head actually represents",
    "Eklavya vs Arjuna: was Drona unfair? the full story",
]


def _load():
    try:
        return json.load(open(STATE))
    except Exception:
        return {}


def _save(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(s, open(STATE, "w"), indent=1, ensure_ascii=False)


def pick_topic():
    if os.environ.get("TOPIC"):
        return os.environ["TOPIC"]
    used = _load().get("used", [])
    pool = [t for t in TOPICS if t not in used]
    if pool:
        return random.choice(pool)
    prompt = ("Suggest ONE lesser-known but well-documented story from Hindu mythology (Ramayana, Mahabharata, "
              "Puranas, Devi Mahatmya) about a warrior, a mysterious demon or a forgotten legend, suitable for a "
              "60-second video. Do NOT repeat any of these: " + "; ".join(used[-80:]) +
              '\nReturn JSON: {"topic": "one-line description in English"}')
    return llm.generate_json(prompt)["topic"]


def mark_used(topic):
    s = _load()
    s["used"] = (s.get("used", []) + [topic])[-400:]
    _save(s)
