"""Dialogue-friendly topics: two or three people, a clash, a reversal. Picked without repeats."""
import json, os, random
from pathlib import Path

STATE = "state/used_topics.json"      # same file the workflow already commits ("Save topic history")
TOPICS = [
    "Karna lectures Krishna about the rules of war while his chariot wheel is stuck in the mud (Mahabharata, Karna Parva)",
    "Karna gives away his divine armor to Indra who came disguised as a beggar, despite Surya's warning (Vana Parva)",
    "Krishna reminds Karna of Draupadi's humiliation and Abhimanyu's death in reply to his plea for dharma",
    "Ravana mocks Hanuman in his court of Lanka, then Hanuman sets Lanka on fire with his burning tail (Ramayana, Sundara Kanda)",
    "Angada's embassy: a monkey prince plants his foot in Ravana's court and challenges anyone to move it (Ramayana, Yuddha Kanda)",
    "Bhishma and Arjuna on the battlefield: the grandsire tells his own killer how to bring him down (Mahabharata, Bhishma Parva)",
    "Draupadi questions the Kuru elders in the dice hall: 'Did he lose himself before he staked me?' (Sabha Parva)",
    "Shakuni and Duryodhana: the dice, the rigged game and the first lie that started a war (Sabha Parva)",
    "Hanuman meets Bhima in the forest: the mighty Pandava cannot lift a monkey's tail (Vana Parva)",
    "Kunti reveals to Karna that he is her eldest son the night before the war (Udyoga Parva)",
    "Krishna begs Karna to switch sides and offers him the throne of Hastinapur; Karna refuses (Udyoga Parva)",
    "Arjuna drops his bow: Krishna's first words of the Bhagavad Gita on the battlefield (Bhishma Parva)",
    "Shiva and Parvati: Parvati tests Shiva's devotion by disguising as a woman who insults him (Shiva Purana)",
    "Ganesha stops Shiva at the door: the story of the boy who guarded Parvati's room (Shiva Purana)",
    "Yama and Savitri: the woman who followed Death and talked him into returning her husband's life (Vana Parva)",
    "Nachiketa asks Yama the question no one dares: what happens after death? (Katha Upanishad)",
    "Prahlada and Hiranyakashipu: 'Is your Vishnu in this pillar?' just before Narasimha appears (Bhagavata Purana)",
    "Vibhishana leaves Lanka: the brother who told Ravana to return Sita and was kicked out of court (Ramayana)",
    "Sita and Ravana in the Ashoka Vatika: a blade of grass between them (Ramayana, Sundara Kanda)",
    "Lakshmana and Surpanakha: the nose that started a war (Ramayana, Aranya Kanda)",
    "Eklavya gives his thumb: Drona's demand and the boy who smiled (Adi Parva)",
    "Ashwatthama and Krishna: the curse after the night raid, 'wander for three thousand years' (Sauptika Parva)",
    "Duryodhana in the lake at the end of the war: Yudhishthira dares him to come out (Shalya Parva)",
    "Gandhari curses Krishna at the end of the war: 'your clan will perish too' (Stri Parva)",
    "Ekalavya vs Arjuna at the archery test: who was the real best archer? (Adi Parva)",
    "Bhima and Duhshasana: the oath Bhima made in the dice hall and how he kept it (Drona Parva)",
    "Abhimanyu enters the chakravyuha: he tells his charioteer he is not afraid (Drona Parva)",
    "Karna and Parashurama: the lie that cost Karna his weapons knowledge and the curse that followed (Shanti Parva)",
    "Hanuman and Ram's ring: Hanuman tells Sita he is Rama's messenger and shows the ring (Sundara Kanda)",
    "Brahma, Shiva and Vishnu argue over who is supreme and the pillar of fire has no end (Shiva Purana, Lingodbhava)",
    "Ravana lifts Mount Kailash and Shiva presses him down with one toe (Ramayana, Uttara Kanda)",
    "Vishvamitra vs Vasishtha: the sage-king who lost every weapon to one stick (Ramayana, Bala Kanda)",
    "Dhritarashtra and Sanjaya: the blind king hears the war described and asks 'who is winning?' (Bhishma Parva)",
    "Krishna and Sudama: the poor friend arrives with a handful of rice (Bhagavata Purana)",
    "Draupadi and Krishna: the single grain of rice that satisfied Durvasa's hunger (Vana Parva)",
    "Indra and Dadhichi: the sage who gave his own bones to make the Vajra (Rig Veda, Puranas)",
    "Rama and Parashurama: the bow that no one could bend (Ramayana, Bala Kanda)",
    "Kumbhakarna wakes up: Ravana begs his giant brother to fight, he warns him once more (Yuddha Kanda)",
    "Yudhishthira and the yaksha: the lake riddles that killed his four brothers (Vana Parva)",
    "Sage Markandeya and Death: the boy who clung to the Shiva lingam (Puranas)",
]


MODERN = [
    "Vaikuntha Helpline: a devotee calls Vishnu's customer support, and Narada is the agent who keeps transferring the call",
    "Hanuman gets a job interview at Lanka Corp and answers every question literally (Sundara Kanda, the burning tail)",
    "Group chat of the Pandavas the night Yudhishthira bets everything in the dice game (Sabha Parva)",
    "Ravana's performance review: ten heads, ten opinions and one fatal mistake about Sita (Ramayana)",
    "Krishna as the world's calmest driving instructor teaching Arjuna on the battlefield (Bhagavad Gita)",
    "Karna's 1-star review of every teacher who rejected him, then Parashurama's reply (Mahabharata)",
    "Indra hears that a sage's penance is getting too powerful and calls HR to send Menaka (Puranas)",
    "Ganesha writes the Mahabharata and tells Vyasa 'no pausing' when the sage tries to slow down (Adi Parva)",
    "Yama tries to take Markandeya's life and Shiva files the complaint (Shiva Purana)",
    "Duryodhana's 'friend zone' speech to Karna: the day he made him king of Anga (Adi Parva)",
    "Hanuman explains the Sanjeevani mountain delivery to a confused delivery app support agent (Yuddha Kanda)",
    "Sugriva and Vali in a family WhatsApp group right before the duel (Kishkindha Kanda)",
]


def pick_topic():
    """-> (topic, style). TOPIC env var (workflow input) wins; otherwise alternate serious face-offs and modern-twist comedy."""
    forced = os.environ.get("TOPIC")
    if forced:
        return forced, "modern" if any(w in forced.lower() for w in ("helpline", "group chat", "interview", "review", "whatsapp")) else "faceoff"
    p = Path(STATE)
    used = (json.loads(p.read_text()) or {}).get("used", []) if p.exists() else []
    style = "modern" if random.random() < 0.45 else "faceoff"
    pool = MODERN if style == "modern" else TOPICS
    left = [t for t in pool if t not in used] or pool
    return random.choice(left), style


def mark_used(t):
    p = Path(STATE)
    p.parent.mkdir(exist_ok=True)
    data = json.loads(p.read_text()) if p.exists() else {"used": []}
    used = data.get("used", [])
    if t in used:
        used.remove(t)
    used.append(t)
    data["used"] = used
    p.write_text(json.dumps(data, indent=1))
