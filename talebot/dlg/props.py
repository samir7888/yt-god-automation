"""SVG props: a built-in library + SVGs invented by the script writer, sanitised, cached as skia Pictures,
and animated (enter / actions / exit) at exact moments, optionally pinned to a spoken word."""
import math, re
import skia
from ..anim.skx import ease

K = "#18142a"      # outline colour used by every built-in prop

def _svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>'

def _grad(i, a, b, vertical=True):
    xy = 'x1="0" y1="0" x2="0" y2="1"' if vertical else 'x1="0" y1="0" x2="1" y2="0"'
    return f'<linearGradient id="{i}" {xy}><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'

GOLDG = _grad("g", "#ffe08a", "#c98a1c")
_spokes = "".join(f'<line x1="100" y1="100" x2="{100+78*math.cos(k*math.pi/6):.1f}" y2="{100+78*math.sin(k*math.pi/6):.1f}"/>' for k in range(12))
_studs = "".join(f'<circle cx="{100+88*math.cos(k*math.pi/6):.1f}" cy="{100+88*math.sin(k*math.pi/6):.1f}" r="5" fill="#f2c14e"/>' for k in range(12))

LIB = {
 "wheel": _svg(200, 200, f'<circle cx="100" cy="100" r="92" fill="none" stroke="{K}" stroke-width="22"/><circle cx="100" cy="100" r="92" fill="none" stroke="#8a5a2b" stroke-width="14"/><circle cx="100" cy="100" r="80" fill="none" stroke="{K}" stroke-width="5"/><g stroke="{K}" stroke-width="13" stroke-linecap="round">{_spokes}</g><g stroke="#a8713a" stroke-width="7" stroke-linecap="round">{_spokes}</g>{_studs}<circle cx="100" cy="100" r="24" fill="#f2c14e" stroke="{K}" stroke-width="5"/><circle cx="100" cy="100" r="10" fill="{K}"/>'),
 "wheel_mud": _svg(260, 230, f'<path d="M0 230 Q30 150 110 160 Q220 130 260 230 Z" fill="#6b4a2b" stroke="{K}" stroke-width="6"/><g transform="translate(30 0)"><circle cx="100" cy="100" r="92" fill="none" stroke="{K}" stroke-width="22"/><circle cx="100" cy="100" r="92" fill="none" stroke="#8a5a2b" stroke-width="14"/><g stroke="{K}" stroke-width="13" stroke-linecap="round">{_spokes}</g><g stroke="#a8713a" stroke-width="7" stroke-linecap="round">{_spokes}</g><circle cx="100" cy="100" r="24" fill="#f2c14e" stroke="{K}" stroke-width="5"/></g><path d="M0 230 Q40 170 120 185 Q210 168 260 230 Z" fill="#7a5632" stroke="{K}" stroke-width="6"/>'),
 "chariot_deck": _svg(1100, 520, f'<defs>{_grad("r","#b8382a","#7e2218")}</defs><rect x="0" y="120" width="1100" height="400" fill="url(#r)" stroke="{K}" stroke-width="8"/><rect x="0" y="100" width="1100" height="36" fill="#f2c14e" stroke="{K}" stroke-width="7"/><rect x="0" y="236" width="1100" height="14" fill="#f2c14e" opacity=".8"/>' + "".join(f'<circle cx="{110+k*220}" cy="360" r="52" fill="none" stroke="#f2c14e" stroke-width="12"/><circle cx="{110+k*220}" cy="360" r="20" fill="#f2c14e" stroke="{K}" stroke-width="4"/>' for k in range(5))),
 "chariot_wreck": _svg(640, 460, f'<g stroke="{K}" stroke-width="7" stroke-linejoin="round"><path d="M40 90 L600 60 L590 300 L60 320 Z" fill="#8a5a2b"/><path d="M40 90 L600 60 L604 90 L44 122 Z" fill="#f2c14e"/><rect x="60" y="150" width="520" height="14" fill="#f2c14e" opacity=".8"/><line x1="610" y1="180" x2="780" y2="260" stroke-width="12"/></g><g transform="translate(120 190)"><circle cx="100" cy="100" r="92" fill="none" stroke="{K}" stroke-width="22"/><circle cx="100" cy="100" r="92" fill="none" stroke="#8a5a2b" stroke-width="14"/><g stroke="{K}" stroke-width="13" stroke-linecap="round">{_spokes}</g><g stroke="#a8713a" stroke-width="7" stroke-linecap="round">{_spokes}</g><circle cx="100" cy="100" r="24" fill="#f2c14e" stroke="{K}" stroke-width="5"/></g>'),
 "bow": _svg(110, 260, f'<path d="M80 10 Q-30 130 80 250" fill="none" stroke="{K}" stroke-width="16" stroke-linecap="round"/><path d="M80 10 Q-30 130 80 250" fill="none" stroke="#9a5f2c" stroke-width="9" stroke-linecap="round"/><line x1="80" y1="10" x2="80" y2="250" stroke="#f3e9d0" stroke-width="3"/><rect x="14" y="112" width="22" height="36" rx="6" fill="#f2c14e" stroke="{K}" stroke-width="4"/>'),
 "arrow": _svg(260, 40, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><line x1="20" y1="20" x2="228" y2="20" stroke-width="9"/><line x1="20" y1="20" x2="228" y2="20" stroke="#d9b36c" stroke-width="4"/><path d="M228 6 L258 20 L228 34 Z" fill="#cfd6e4"/><path d="M6 6 L40 20 L6 34 L22 20 Z" fill="#d0342c"/></g>'),
 "arrow_fire": _svg(260, 60, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><line x1="20" y1="30" x2="228" y2="30" stroke-width="9"/><path d="M228 16 L258 30 L228 44 Z" fill="#cfd6e4"/><path d="M6 16 L40 30 L6 44 L22 30 Z" fill="#d0342c"/></g><path d="M200 30 Q170 -6 150 30 Q170 56 200 30 Z" fill="#ff9a2e"/><path d="M190 30 Q172 10 160 30 Q172 48 190 30Z" fill="#ffe27a"/>'),
 "quiver": _svg(90, 170, f'<path d="M20 30 L70 30 L62 160 L28 160 Z" fill="#7a4a2a" stroke="{K}" stroke-width="5"/><rect x="18" y="26" width="54" height="14" fill="#f2c14e" stroke="{K}" stroke-width="4"/>' + "".join(f'<line x1="{30+k*15}" y1="30" x2="{26+k*17}" y2="-10" stroke="{K}" stroke-width="5"/><path d="M{22+k*17} -6 L{30+k*17} -6 L{26+k*17} 6Z" fill="#d0342c"/>' for k in range(3))),
 "sword": _svg(60, 240, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><path d="M30 4 L42 150 L18 150 Z" fill="#dfe6f2"/><line x1="30" y1="14" x2="30" y2="140" stroke="#9aa6bd" stroke-width="3"/><rect x="2" y="150" width="56" height="14" rx="5" fill="#f2c14e"/><rect x="24" y="164" width="12" height="52" fill="#7a3a2a"/><circle cx="30" cy="224" r="10" fill="#f2c14e"/></g>'),
 "mace": _svg(90, 240, f'<g stroke="{K}" stroke-width="5"><rect x="38" y="90" width="14" height="140" rx="5" fill="#7a3a2a"/><circle cx="45" cy="52" r="44" fill="url(#g)"/><circle cx="45" cy="52" r="18" fill="#ffe9a8"/>' + "".join(f'<path d="M{45+40*math.cos(k*math.pi/4)-7:.0f} {52+40*math.sin(k*math.pi/4):.0f} L{45+58*math.cos(k*math.pi/4):.0f} {52+58*math.sin(k*math.pi/4):.0f} L{45+40*math.cos(k*math.pi/4)+7:.0f} {52+40*math.sin(k*math.pi/4):.0f}Z" fill="#c98a1c"/>' for k in range(8)) + f'</g><defs>{GOLDG}</defs>'),
 "shield": _svg(170, 170, f'<defs>{GOLDG}</defs><circle cx="85" cy="85" r="78" fill="#7a3a2a" stroke="{K}" stroke-width="7"/><circle cx="85" cy="85" r="58" fill="none" stroke="url(#g)" stroke-width="10"/><circle cx="85" cy="85" r="22" fill="url(#g)" stroke="{K}" stroke-width="5"/>'),
 "trident": _svg(120, 290, f'<defs>{GOLDG}</defs><g stroke="{K}" stroke-width="5" stroke-linejoin="round"><rect x="54" y="60" width="12" height="226" rx="4" fill="#6b4a2b"/><path d="M60 10 L74 54 L46 54Z" fill="url(#g)"/><path d="M14 20 L28 62 L2 62Z" fill="url(#g)"/><path d="M106 20 L118 62 L92 62Z" fill="url(#g)"/><path d="M12 62 Q12 100 60 100 Q108 100 108 62" fill="none" stroke-width="12"/><path d="M12 62 Q12 100 60 100 Q108 100 108 62" fill="none" stroke="#ffd36b" stroke-width="6"/></g>'),
 "staff": _svg(60, 400, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><rect x="24" y="30" width="12" height="368" rx="5" fill="#8a5a2b"/><circle cx="30" cy="22" r="18" fill="#c98a1c"/><circle cx="30" cy="22" r="7" fill="#f2c14e"/></g>'),
 "spear": _svg(60, 330, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><rect x="26" y="70" width="9" height="256" fill="#8a5a2b"/><path d="M30 4 L46 78 L14 78Z" fill="#dfe6f2"/><path d="M26 82 L4 130 L26 112Z M35 82 L56 130 L35 112Z" fill="#d0342c"/></g>'),
 "crown": _svg(150, 130, f'<defs>{GOLDG}</defs><path d="M10 110 L16 30 L48 70 L75 8 L102 70 L134 30 L140 110 Z" fill="url(#g)" stroke="{K}" stroke-width="6" stroke-linejoin="round"/><circle cx="75" cy="40" r="10" fill="#d0342c" stroke="{K}" stroke-width="4"/><circle cx="36" cy="90" r="7" fill="#4aa3e8" stroke="{K}" stroke-width="3"/><circle cx="114" cy="90" r="7" fill="#4aa3e8" stroke="{K}" stroke-width="3"/>'),
 "kavach": _svg(190, 200, f'<defs>{GOLDG}</defs><path d="M20 20 Q95 -4 170 20 L160 130 Q95 210 30 130 Z" fill="url(#g)" stroke="{K}" stroke-width="7"/><path d="M95 14 L95 176" stroke="{K}" stroke-width="5" opacity=".5"/><circle cx="95" cy="80" r="26" fill="#ffefb8" stroke="{K}" stroke-width="5"/><circle cx="95" cy="80" r="10" fill="#e7771e"/><path d="M40 60 Q95 90 150 60" fill="none" stroke="{K}" stroke-width="4" opacity=".5"/>'),
 "kundal": _svg(150, 90, f'<defs>{GOLDG}</defs><g stroke="{K}" stroke-width="5"><circle cx="38" cy="38" r="26" fill="none" stroke-width="12"/><circle cx="38" cy="38" r="26" fill="none" stroke="url(#g)" stroke-width="7"/><circle cx="112" cy="38" r="26" fill="none" stroke-width="12"/><circle cx="112" cy="38" r="26" fill="none" stroke="url(#g)" stroke-width="7"/><circle cx="38" cy="72" r="9" fill="#e7771e"/><circle cx="112" cy="72" r="9" fill="#e7771e"/></g>'),
 "sun": _svg(200, 200, '<defs><radialGradient id="s"><stop offset="0" stop-color="#fff6c8"/><stop offset=".6" stop-color="#ffc94a"/><stop offset="1" stop-color="#ff8a1e" stop-opacity="0"/></radialGradient></defs><circle cx="100" cy="100" r="98" fill="url(#s)"/><circle cx="100" cy="100" r="42" fill="#ffe58a" stroke="#ffb02e" stroke-width="5"/>' + "".join(f'<path d="M{100+52*math.cos(k*math.pi/8):.0f} {100+52*math.sin(k*math.pi/8):.0f} L{100+86*math.cos(k*math.pi/8+0.1):.0f} {100+86*math.sin(k*math.pi/8+0.1):.0f} L{100+86*math.cos(k*math.pi/8-0.1):.0f} {100+86*math.sin(k*math.pi/8-0.1):.0f}Z" fill="#ffb02e"/>' for k in range(16))),
 "lotus": _svg(160, 120, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><path d="M80 112 Q30 100 18 50 Q60 60 80 112Z" fill="#f48fb1"/><path d="M80 112 Q130 100 142 50 Q100 60 80 112Z" fill="#f48fb1"/><path d="M80 112 Q48 80 56 22 Q90 50 80 112Z" fill="#f8bbd0"/><path d="M80 112 Q112 80 104 22 Q70 50 80 112Z" fill="#f8bbd0"/><path d="M80 112 Q64 70 80 8 Q96 70 80 112Z" fill="#fce4ec"/></g>'),
 "conch": _svg(140, 130, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><path d="M14 80 Q20 20 80 14 Q130 20 126 70 Q120 116 70 118 Q30 118 14 80Z" fill="#f8efe0"/><path d="M40 78 Q50 40 84 42 Q104 50 96 76 Q86 94 62 90" fill="none"/><path d="M126 70 L138 40 L116 54Z" fill="#f2c14e"/></g>'),
 "chakra": _svg(180, 180, f'<defs>{GOLDG}</defs><circle cx="90" cy="90" r="64" fill="none" stroke="{K}" stroke-width="16"/><circle cx="90" cy="90" r="64" fill="none" stroke="url(#g)" stroke-width="9"/>' + "".join(f'<path d="M{90+60*math.cos(k*math.pi/8-.12):.0f} {90+60*math.sin(k*math.pi/8-.12):.0f} L{90+86*math.cos(k*math.pi/8):.0f} {90+86*math.sin(k*math.pi/8):.0f} L{90+60*math.cos(k*math.pi/8+.12):.0f} {90+60*math.sin(k*math.pi/8+.12):.0f}Z" fill="url(#g)" stroke="{K}" stroke-width="3"/>' for k in range(16)) + f'<circle cx="90" cy="90" r="16" fill="#ffe9a8" stroke="{K}" stroke-width="4"/>'),
 "scroll": _svg(170, 130, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><rect x="20" y="18" width="130" height="94" fill="#f3e3b8"/><rect x="8" y="12" width="14" height="106" rx="7" fill="#c98a1c"/><rect x="148" y="12" width="14" height="106" rx="7" fill="#c98a1c"/><g stroke-width="4" opacity=".6"><line x1="36" y1="42" x2="132" y2="42"/><line x1="36" y1="62" x2="132" y2="62"/><line x1="36" y1="82" x2="110" y2="82"/></g></g>'),
 "flame": _svg(110, 150, '<path d="M55 6 Q96 60 92 100 Q88 144 55 146 Q18 144 18 100 Q16 70 40 40 Q42 64 56 70 Q50 40 55 6Z" fill="#ff7a1e" stroke="#18142a" stroke-width="5"/><path d="M55 56 Q80 92 74 116 Q68 140 55 140 Q38 138 36 116 Q36 96 55 56Z" fill="#ffd45a"/>'),
 "diya": _svg(130, 100, '<path d="M10 56 Q65 110 120 56 Z" fill="#c26b2a" stroke="#18142a" stroke-width="5"/><path d="M62 54 Q82 30 64 4 Q40 28 62 54Z" fill="#ff9a2e"/><path d="M62 50 Q72 34 64 20 Q54 34 62 50Z" fill="#ffe27a"/>'),
 "flag": _svg(140, 230, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><rect x="16" y="6" width="9" height="222" fill="#7a4a2a"/><path d="M25 14 L128 46 L25 86Z" fill="#d0342c"/><circle cx="62" cy="48" r="10" fill="#f2c14e"/></g>'),
 "drum": _svg(190, 130, f'<g stroke="{K}" stroke-width="5"><path d="M20 20 Q95 -2 170 20 L160 110 Q95 128 30 110Z" fill="#a8582a"/><ellipse cx="95" cy="22" rx="76" ry="16" fill="#f3e3b8"/><path d="M30 40 L50 108 M70 44 L84 118 M110 44 L102 118 M150 40 L136 108" fill="none" stroke="#f2c14e" stroke-width="5"/></g>'),
 "throne": _svg(240, 280, f'<defs>{GOLDG}</defs><g stroke="{K}" stroke-width="6" stroke-linejoin="round"><path d="M40 20 Q120 -10 200 20 L190 150 L50 150Z" fill="#a8302a"/><path d="M40 20 Q120 -10 200 20" fill="none" stroke="url(#g)" stroke-width="14"/><rect x="30" y="150" width="180" height="40" fill="url(#g)"/><rect x="40" y="190" width="160" height="80" fill="#7e2218"/><circle cx="120" cy="80" r="26" fill="url(#g)"/></g>'),
 "skull": _svg(110, 120, f'<g stroke="{K}" stroke-width="5"><path d="M55 6 Q104 6 104 56 Q104 76 86 84 L86 108 L24 108 L24 84 Q6 76 6 56 Q6 6 55 6Z" fill="#f3efe4"/><circle cx="36" cy="58" r="14" fill="{K}"/><circle cx="74" cy="58" r="14" fill="{K}"/><path d="M55 72 L47 88 L63 88Z" fill="{K}"/></g>'),
 "feather": _svg(70, 200, f'<path d="M35 196 Q34 120 38 20" fill="none" stroke="{K}" stroke-width="5"/><path d="M38 20 Q80 70 36 150 Q-4 80 38 20Z" fill="#2f9e6f" stroke="{K}" stroke-width="4"/><ellipse cx="37" cy="64" rx="14" ry="20" fill="#2a6fd6" stroke="{K}" stroke-width="3"/><ellipse cx="37" cy="64" rx="6" ry="10" fill="#56d3c0"/>'),
 "vajra": _svg(110, 280, f'<defs>{GOLDG}</defs><g stroke="{K}" stroke-width="5" stroke-linejoin="round"><rect x="46" y="100" width="18" height="80" fill="url(#g)"/><ellipse cx="55" cy="140" rx="30" ry="14" fill="url(#g)"/><path d="M55 8 Q96 60 70 100 L40 100 Q14 60 55 8Z" fill="url(#g)"/><path d="M55 272 Q96 220 70 180 L40 180 Q14 220 55 272Z" fill="url(#g)"/></g><path d="M55 30 L48 70 L62 70 L55 100" fill="none" stroke="#9ad7ff" stroke-width="4"/>'),
 "bolt": _svg(90, 170, '<path d="M54 4 L8 94 L40 94 L26 166 L84 62 L50 62 L66 4Z" fill="#ffe96b" stroke="#18142a" stroke-width="5" stroke-linejoin="round"/>'),
 "sparkle": _svg(100, 100, '<path d="M50 2 Q54 46 98 50 Q54 54 50 98 Q46 54 2 50 Q46 46 50 2Z" fill="#fff3b0" stroke="#ffb02e" stroke-width="3"/>'),
 "exclaim": _svg(70, 140, '<path d="M20 6 L50 6 L44 88 L26 88Z" fill="#ff4a3a" stroke="#18142a" stroke-width="5" stroke-linejoin="round"/><circle cx="35" cy="116" r="14" fill="#ff4a3a" stroke="#18142a" stroke-width="5"/>'),
 "question": _svg(90, 140, '<path d="M18 42 Q20 8 46 8 Q74 8 74 38 Q74 58 50 70 Q42 76 42 92" fill="none" stroke="#18142a" stroke-width="22" stroke-linecap="round"/><path d="M18 42 Q20 8 46 8 Q74 8 74 38 Q74 58 50 70 Q42 76 42 92" fill="none" stroke="#ffd34a" stroke-width="12" stroke-linecap="round"/><circle cx="42" cy="124" r="13" fill="#ffd34a" stroke="#18142a" stroke-width="5"/>'),
 "tear": _svg(50, 76, '<path d="M25 4 Q48 38 44 54 Q40 72 25 72 Q10 72 6 54 Q2 38 25 4Z" fill="#8ad8ff" stroke="#18142a" stroke-width="4"/>'),
 "heart": _svg(110, 100, '<path d="M55 94 Q4 56 12 28 Q24 4 55 30 Q86 4 98 28 Q106 56 55 94Z" fill="#ef476f" stroke="#18142a" stroke-width="5" stroke-linejoin="round"/>'),
 "cloud": _svg(220, 110, '<path d="M30 96 Q2 96 6 70 Q10 50 36 52 Q40 20 76 24 Q96 4 126 22 Q160 14 168 46 Q206 46 208 74 Q208 98 176 96Z" fill="#fff" stroke="#c9d2e6" stroke-width="5"/>'),
 "moon": _svg(100, 100, '<path d="M70 8 Q20 20 20 56 Q20 90 70 94 Q40 70 46 44 Q52 22 70 8Z" fill="#fff3c4" stroke="#18142a" stroke-width="4"/>'),
 "tent": _svg(250, 190, f'<g stroke="{K}" stroke-width="6" stroke-linejoin="round"><path d="M10 180 L125 14 L240 180Z" fill="#c9a86a"/><path d="M125 14 L125 180 L70 180Z" fill="#b08f55"/><path d="M104 180 L125 100 L146 180Z" fill="#3b2a1a"/></g>'),
 "bag": _svg(110, 120, f'<g stroke="{K}" stroke-width="5"><path d="M30 20 Q55 -2 80 20 L96 58 Q112 104 55 112 Q-2 104 14 58Z" fill="#a8742f"/><path d="M30 20 L80 20" stroke-width="9"/><circle cx="55" cy="70" r="16" fill="#f2c14e"/></g>'),
 "coin": _svg(80, 80, f'<circle cx="40" cy="40" r="34" fill="#f2c14e" stroke="{K}" stroke-width="5"/><circle cx="40" cy="40" r="22" fill="none" stroke="#c98a1c" stroke-width="4"/>'),
 "snake": _svg(170, 130, f'<path d="M10 110 Q40 40 70 100 Q100 150 130 70 Q150 20 160 30" fill="none" stroke="{K}" stroke-width="26" stroke-linecap="round"/><path d="M10 110 Q40 40 70 100 Q100 150 130 70 Q150 20 160 30" fill="none" stroke="#3aa05a" stroke-width="16" stroke-linecap="round"/><circle cx="154" cy="28" r="14" fill="#3aa05a" stroke="{K}" stroke-width="5"/><circle cx="158" cy="24" r="3" fill="{K}"/>'),
 "hourglass": _svg(90, 140, f'<g stroke="{K}" stroke-width="5" stroke-linejoin="round"><rect x="8" y="4" width="74" height="12" rx="4" fill="#c98a1c"/><rect x="8" y="124" width="74" height="12" rx="4" fill="#c98a1c"/><path d="M16 16 L74 16 L48 70 L74 124 L16 124 L42 70Z" fill="#cfeaff" opacity=".7"/><path d="M28 24 L62 24 L45 56Z M30 118 L60 118 L45 92Z" fill="#f2c14e" stroke="none"/></g>'),
 "bell": _svg(90, 110, f'<g stroke="{K}" stroke-width="5"><path d="M45 8 Q80 14 80 62 L88 84 L2 84 L10 62 Q10 14 45 8Z" fill="#f2c14e"/><circle cx="45" cy="94" r="10" fill="#c98a1c"/></g>'),
 "pot": _svg(110, 130, f'<g stroke="{K}" stroke-width="5"><path d="M30 28 Q4 60 18 100 Q55 128 92 100 Q106 60 80 28Z" fill="#c26b2a"/><rect x="26" y="18" width="58" height="14" rx="6" fill="#e08a3c"/><path d="M55 4 Q70 -2 70 14 Q55 20 40 14 Q42 -2 55 4Z" fill="#5fae5a"/></g>'),
}
SAFE_TAGS = {"svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "defs", "lineargradient",
             "radialgradient", "stop", "clippath", "title"}


def sanitize(svg):
    """Keep only drawing primitives; reject anything with scripts/links/images. Returns clean SVG or None."""
    if not isinstance(svg, str) or len(svg) > 6000 or "<svg" not in svg:
        return None
    if re.search(r"<\s*(script|image|foreignobject|use|animate|set|style|text|a)\b|on\w+\s*=|href|javascript:|url\(\s*['\"]?https?:|<!ENTITY", svg, re.I):
        return None
    tags = re.findall(r"<\s*/?\s*([A-Za-z][\w:-]*)", svg)
    if len(tags) > 160 or any(t.lower() not in SAFE_TAGS for t in tags):
        return None
    svg = svg.strip()
    if "xmlns" not in svg:
        svg = svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    if "viewBox" not in svg:
        return None
    return svg


class Bank:
    """Compiles SVG strings into cached skia Pictures."""

    def __init__(self, custom=None):
        self.src = dict(LIB)
        self.bad = []
        for name, svg in (custom or {}).items():
            clean = sanitize(svg)
            if clean and self._compile(clean):
                self.src[name] = clean
            else:
                self.bad.append(name)
        self.pics = {}

    @staticmethod
    def _compile(svg):
        try:
            return skia.SVGDOM.MakeFromStream(skia.MemoryStream.MakeCopy(svg.encode())) is not None
        except Exception:
            return False

    def has(self, name):
        return name in self.src

    def pic(self, name):
        if name not in self.pics:
            svg = self.src.get(name) or LIB["sparkle"]
            dom = skia.SVGDOM.MakeFromStream(skia.MemoryStream.MakeCopy(svg.encode()))
            m = re.search(r'viewBox="\s*([-\d.]+)[ ,]+([-\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)', svg)
            w, h = (float(m.group(3)), float(m.group(4))) if m else (100.0, 100.0)
            rec = skia.PictureRecorder()
            cv = rec.beginRecording(w, h)
            dom.setContainerSize(skia.Size(w, h))
            dom.render(cv)
            self.pics[name] = (rec.finishRecordingAsPicture(), w, h)
        return self.pics[name]

    def draw(self, c, name, x, y, height, rot=0.0, alpha=1.0, flip=False, anchor=(0.5, 0.5), sx=1.0, sy=1.0):
        pic, w, h = self.pic(name)
        s = height / h
        c.save()
        c.translate(x, y)
        if rot:
            c.rotate(rot)
        c.scale(s * sx * (-1 if flip else 1), s * sy)
        c.translate(-w * anchor[0], -h * anchor[1])
        if alpha < 0.99:
            c.saveLayerAlpha(None, int(255 * max(0, alpha)))
            c.drawPicture(pic)
            c.restore()
        else:
            c.drawPicture(pic)
        c.restore()


# ----------------------------------------------------------------------------- animation
def _t_of(a, words, default=0.0):
    """Start time (s, relative to the shot) of an action: 'at_word' pins it to a spoken word."""
    if a.get("at_word") is not None and words:
        i = max(0, min(len(words) - 1, int(a["at_word"])))
        return words[i][0] + float(a.get("delay", 0))
    return float(a.get("at", default))


def state(p, t, words):
    """-> dict(x,y,rot,sx,sy,alpha) or None when the prop is not on screen at time t."""
    x, y = float(p["x"]), float(p["y"])
    rot, sx, sy, al = float(p.get("rot", 0)), 1.0, 1.0, 1.0
    enter = p.get("enter") or {"type": "none"}
    et = _t_of(enter, words, 0.0)
    ed = max(0.05, float(enter.get("dur", 0.4)))
    ty = enter.get("type", "none")
    if t < et and ty != "none":
        return None
    if ty != "none":
        k = min(1.0, (t - et) / ed)
        if ty == "pop":
            s = ease(k) * (1 + 0.18 * math.sin(k * math.pi)); sx = sy = s
        elif ty == "drop":
            fall = (1 - ease(k)); y -= 700 * fall * fall
            if k >= 1: y += 0
        elif ty == "slide_left":
            x -= 520 * (1 - ease(k)); al = min(1, k * 3)
        elif ty == "slide_right":
            x += 520 * (1 - ease(k)); al = min(1, k * 3)
        elif ty == "fade":
            al = ease(k)
        elif ty == "grow":
            sx = sy = 0.2 + 0.8 * ease(k); al = min(1, k * 2)
        elif ty == "rise":
            y += 200 * (1 - ease(k)); al = ease(k)
    ex = p.get("exit")
    if ex:
        xt = _t_of(ex, words, 99)
        xd = max(0.05, float(ex.get("dur", 0.4)))
        if t >= xt + xd:
            return None
        if t >= xt:
            k = ease((t - xt) / xd)
            if ex.get("type", "fade") == "fall":
                y += 900 * k * k
            elif ex.get("type") == "shrink":
                sx *= 1 - k; sy *= 1 - k
            al *= 1 - k
    for a in sorted(p.get("do") or [], key=lambda a: _t_of(a, words)):
        at = _t_of(a, words)
        d = max(0.05, float(a.get("dur", 0.6)))
        ty = a.get("type")
        if t < at:
            continue
        k = min(1.0, (t - at) / d)
        if ty == "fly":
            to = a.get("to", [x, y]); fr = a.get("from") or [x, y]
            arc = float(a.get("arc", 0))
            e = ease(k) if a.get("ease", 1) else k
            x = fr[0] + (to[0] - fr[0]) * e
            y = fr[1] + (to[1] - fr[1]) * e - arc * 4 * e * (1 - e)
            if a.get("point", True):
                dx, dy = to[0] - fr[0], to[1] - fr[1]
                rot = math.degrees(math.atan2(dy - arc * 4 * (1 - 2 * e) * 0, dx)) + float(a.get("rot_off", 0))
        elif ty == "move":
            to = a.get("to", [x, y]); e = ease(k)
            x, y = x + (to[0] - x) * e, y + (to[1] - y) * e
        elif ty == "fall":
            y += 1100 * k * k
            rot += 120 * k
        elif ty == "spin":
            rot += float(a.get("rate", 240)) * (t - at)
        elif ty == "swing":
            amp, rate = float(a.get("amp", 40)), float(a.get("rate", 5))
            if t - at < d * float(a.get("cycles", 1.0)) or d > 5:
                rot += amp * math.sin((t - at) * rate)
        elif ty == "shake" and t - at < d:
            amp = float(a.get("amp", 10)) * (1 - k)
            x += amp * math.sin(t * 61); y += amp * math.cos(t * 53)
        elif ty == "float":
            y += float(a.get("amp", 14)) * math.sin((t - at) * 2.4)
        elif ty == "pulse":
            s = 1 + float(a.get("amp", 0.12)) * math.sin((t - at) * 5)
            sx *= s; sy *= s
        elif ty == "grow":
            s = 1 + (float(a.get("to", 1.5)) - 1) * ease(k); sx *= s; sy *= s
        elif ty == "shrink":
            s = 1 - (1 - float(a.get("to", 0.0))) * ease(k); sx *= s; sy *= s
        elif ty == "blink":
            al *= 0.35 + 0.65 * abs(math.sin((t - at) * 14)) if k < 1 else 1
        elif ty == "flash":
            al *= 0.4 + 0.6 * (abs(math.sin((t - at) * 9)) if t - at < d else 1)
    return dict(x=x, y=y, rot=rot, sx=sx, sy=sy, alpha=al)
