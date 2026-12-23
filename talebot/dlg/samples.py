"""Hand-written Hindi example script (also the offline test fixture): Karna gives his kavach to a disguised Indra
(Mahabharata, Vana Parva - Kundalaharana: Surya warns him; Karna gives anyway and asks for Indra's Shakti)."""


def _l(speaker, text, emotion, gesture="idle", frame=None, tension=0.6, pause=0.14, **kw):
    return dict(speaker=speaker, text=text, emotion=emotion, gesture=gesture, frame=frame, tension=tension, pause=pause, **kw)


_K, _I, _S = dict(name="Karna", x=0.28, facing=1), dict(name="Indra", x=0.72, facing=-1), dict(name="Surya", x=0.72, facing=-1)

SAMPLE = dict(
    title="कर्ण ने जान जानकर भी कवच क्यों दिया? | Mahabharata",
    pov="जब देवराज इन्द्र ने कर्ण से उसकी जान माँगी",
    thumb_text="जान या वचन?",
    end_card="कर्ण सही था या गलत?",
    description="भेष बदलकर आए इन्द्र ने कर्ण से उसका कवच माँगा। कर्ण सच जानता था, फिर भी उसने दान दिया।\n\nमहाभारत के वन पर्व की कथा।",
    tags=["कर्ण", "कर्ण का कवच", "इन्द्र", "महाभारत कथा", "karna", "karna kavach kundal", "mahabharata hindi", "दानवीर कर्ण"],
    hashtags=["#Mahabharata", "#कर्ण", "#महाभारत", "#Shorts"], sources=["महाभारत, वन पर्व (कुण्डलाहरण)"],
    cast=dict(
        Karna=dict(gender="male", voice="proud", skin="#D9A066", hair="#3a2418", outfit="armor", headwear="sun_crown", top="#7a4a2a",
                   top2="#EBBE46", bottom="#B02A2A", extras=["cape", "earrings", "armlets"], cape="#8e1f2c"),
        Indra=dict(gender="male", voice="villain", skin="#C98E5A", hair="#d8d8d8", outfit="robe", headwear="jata", top="#E07A20",
                   top2="#F0C050", extras=["long_beard", "ash", "tilak"], holds="staff", scale=0.95),
        Surya=dict(gender="male", voice="calm_god", skin="#F2A33A", hair="#5a2a10", outfit="bare", headwear="crown_tall", top="#E8C23A",
                   top2="#E8C23A", bottom="#F6D26A", extras=["garland", "moustache"], aura="#FFC74A", scale=1.05),
    ),
    custom_props={},
    scenes=[
        dict(env=dict(kind="river", time="dawn", fx=["birds"]), chars=[_K, _I],
             set=[dict(name="sun", x=0.78, y=0.46, h=0.3, layer="back", enter=dict(type="rise", dur=1.2))],
             lines=[
                 _l("Indra", "कर्ण! अपना कवच मुझे दे दो। अभी!", "shout", "point", "close", 0.85, sfx=[dict(name="clang", at_word=2)]),
                 _l("Karna", "तुम... कोई साधारण ब्राह्मण नहीं हो।", "shock", "point", "close", 0.75),
             ]),
        dict(env=dict(kind="heaven", time="night", fx=["fog"]), flashback=True, chars=[_K, _S],
             set=[dict(name="moon", x=0.5, y=0.22, h=0.1, layer="back")],
             lines=[
                 _l("Surya", "सावधान बेटा! कल इन्द्र भेष बदलकर आएगा।", "shout", "raise_finger", "medium", 0.7, sfx=[dict(name="gong", at_word=0)]),
                 _l("Surya", "कवच गया, तो तुम्हारी जान भी जाएगी!", "angry", "fist", "close", 0.85, impact=True, cutaway="kavach"),
                 _l("Karna", "पिताजी, मेरे द्वार से कोई खाली नहीं लौटता।", "determined", "chest", "close", 0.75),
             ]),
        dict(env=dict(kind="river", time="dusk", fx=["embers"]), chars=[_K, _I],
             set=[dict(name="sun", x=0.22, y=0.5, h=0.34, layer="back")],
             lines=[
                 _l("Indra", "सब जानकर भी दोगे?", "mock", "shrug", "close", 0.8, pause=0.25),
                 _l("Karna", "जानता हूँ, ये कवच मेरी साँस है।", "grief", "clutch", "medium", 0.85),
                 _l("Karna", "फिर भी... लीजिए!", "determined", "spread", "medium", 0.95, impact=True,
                    props=[dict(name="kavach", x=0.28, y=0.6, h=0.13, layer="front", attach="Karna.chest", enter=dict(type="pop", at_word=0),
                                do=[dict(type="fly", at_word=2, dur=0.8, to=[0.72, 0.56], arc=200, point=False)])]),
                 _l("Narrator", "और कर्ण ने अपना कवच उतार दिया।", "awe", tension=0.9, pause=0.25, cutaway="kavach", sfx=[dict(name="heartbeat", at_word=0)]),
                 _l("Indra", "माँगो कर्ण... बदले में क्या चाहिए?", "sad", "head_down", "close", 0.7),
             ]),
        dict(env=dict(kind="battlefield", time="storm", fx=["dust", "embers"]), chars=[_K, _I],
             set=[dict(name="flag", x=0.9, y=0.68, h=0.2, layer="back")],
             lines=[
                 _l("Karna", "आपकी अमोघ शक्ति!", "smug", "point_up", "close", 0.9, sfx=[dict(name="clang", at_word=2)]),
                 _l("Narrator", "एक ऐसा अस्त्र, जो केवल एक बार चलेगा।", "awe", tension=0.9, cutaway="vajra"),
                 _l("Karna", "कवच आपका हुआ। नाम मेरा रहेगा।", "calm", "chest", "close", 0.4, pause=0.0, sfx=[dict(name="bell", at_word=0)]),
             ]),
    ],
)
