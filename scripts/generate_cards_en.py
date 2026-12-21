#!/usr/bin/env python3
"""Generate translation/cards_en.json for all 540 card, demon, and summoner records using SMT English names."""

import json
from pathlib import Path

# Official SMT English names (abbreviated cleanly where needed to fit the 8-byte ROM field)
NAMES_BY_ID: dict[int, str] = {
    1: "Vishnu", 2: "Phoenix", 3: "Mikazuch", 4: "Masakado", 5: "Azazel",
    6: "Berserk", 7: "Longinus", 8: "Satan", 9: "Ganesha", 10: "Shiva",
    11: "Set", 12: "Narasimh", 13: "Futsunsh", 14: "Cybele", 15: "Ryu-1",
    16: "Sraosha", 17: "Amen-Ra", 18: "Bodicon", 19: "Diana", 20: "Ahriman",
    21: "Ogun", 22: "Illuyank", 23: "Ba", 24: "Rukh", 25: "Lilim",
    26: "Common-1", 27: "Kikimora", 28: "Grayman", 29: "Dullahan", 30: "Basilisk",
    31: "Legion", 32: "Purson", 33: "Makara", 34: "Tangata", 35: "Acheri",
    36: "Kikuri", 37: "Angel", 38: "Caladri", 39: "Pixie", 40: "Kwancha",
    41: "Hypnos", 42: "Sandman", 43: "Stolas", 44: "Oshira", 45: "Byakko",
    46: "Virtue", 47: "Kokakuch", 48: "Marut", 49: "Pachacam", 50: "PyroJack",
    51: "J.Frost", 52: "Nekomata", 53: "Nyx", 54: "Vidofnir", 55: "Yatsufus",
    56: "GargantQ", 57: "Stymphal", 58: "Zaqqum", 59: "Alraune", 60: "Mothman",
    61: "Archangl", 62: "Silky", 63: "Vivian", 64: "Gurulu", 65: "JerseyDv",
    66: "Undine", 67: "Sarasvat", 68: "Eros", 69: "Loki", 70: "Xiuhtec",
    71: "Todomeki", 72: "Khonsu", 73: "Buraq", 74: "Haniel", 75: "Tonatiuh",
    76: "WildHunt", 77: "Jahi", 78: "Yaksha", 79: "Onmoraki", 80: "Jubokko",
    81: "Fenrir", 82: "Padlock", 83: "Kau", 84: "Nue", 85: "Ashinaga",
    86: "Speedy", 87: "Sylph", 88: "Slime", 89: "Suparna", 90: "Anubis",
    91: "Lakshmi", 92: "Kukunoch", 93: "Chimera", 94: "Sleipnir", 95: "Siegfrd",
    96: "Thor", 97: "Leanan", 98: "Kanaloa", 99: "Susano-o", 100: "Metatron",
    101: "Furiae", 102: "MuuShuwu", 103: "Yowie", 104: "Girimehk", 105: "Uwabami",
    106: "Kudlak", 107: "Nezha", 108: "Pele", 109: "Taihou", 110: "Inaba",
    111: "Dokkaebi", 112: "Persephn", 113: "Brigid", 114: "Airavata", 115: "Gun 2P",
    116: "Gun 3P", 117: "Catapult", 118: "SurprisA", 119: "Program", 120: "Med 3P",
    121: "Barong", 122: "Quetzal", 123: "Princip", 124: "Rangda", 125: "MohShuvu",
    126: "Ogre", 127: "ZombCop", 128: "Macabre", 129: "Daphne", 130: "Taotie",
    131: "Cemosi", 132: "Bilwis", 133: "Mandrake", 134: "Taowu", 135: "Waira",
    136: "Agony", 137: "Tezcatl", 138: "Eligor", 139: "Billiken", 140: "IpponDat",
    141: "Narciss", 142: "Tlaloc", 143: "Genbu", 144: "Kamapuaa", 145: "Heket",
    146: "Lollui", 147: "Orthrus", 148: "Angel-2", 149: "Sanshou", 150: "Dominion",
    151: "Tyr", 152: "Oberon", 153: "Apsu", 154: "Kanbari", 155: "Incubus",
    156: "Amazon", 157: "Cernunns", 158: "Mamedanu", 159: "Chagrin", 160: "Doppelg",
    161: "Kamiotok", 162: "Takuhi", 163: "Succubus", 164: "Pales", 165: "Mushussu",
    166: "Melchizd", 167: "Yatagara", 168: "Haoma", 169: "Seiryu", 170: "Kelpie",
    171: "Valkyrie", 172: "Saturnus", 173: "Hresvelg", 174: "Erlkonig", 175: "Kashima",
    176: "Prometh", 177: "Salamndr", 178: "GargantX", 179: "Patrimpa", 180: "Katakira",
    181: "Dwarf", 182: "YukiJoro", 183: "Balor", 184: "Python", 185: "Strigoii",
    186: "Parvati", 187: "Nandi", 188: "Hitokoto", 189: "Morrigan", 190: "Yamachch",
    191: "Nadja", 192: "Alice", 193: "Juggler", 194: "Dullahan", 195: "Power",
    196: "Halphas", 197: "Pabilsag", 198: "Yurlung", 199: "Jeanne", 200: "Hanuman",
    201: "Yuria", 202: "SakiMitm", 203: "KushiMit", 204: "AraMitam", 205: "NigiMitm",
    206: "Shouki", 207: "Ooyamats", 208: "Hellhnd", 209: "Oomagats", 210: "Obariyon",
    211: "Beast-1", 212: "Mokoi", 213: "Azumi", 214: "Chonchon", 215: "Audrey",
    216: "Rhadaman", 217: "DragQuen", 218: "Nidhogg", 219: "KChopper", 220: "Vesta",
    221: "Nyarlmot", 222: "Satanael", 223: "BaiSuzhn", 224: "Yaka", 225: "Lailah",
    226: "Itsumade", 227: "Harpy", 228: "Gun 4P", 229: "MGun 2P", 230: "MGun 3P",
    231: "EnSonar", 232: "GUMP", 233: "IcarusWg", 234: "SurprisB", 235: "ItenSwd",
    236: "SeikoSwd", 237: "FoolStn", 238: "Med 7P", 239: "Hi-Prog", 240: "Inui",
    241: "Shiisaa", 242: "BlkMaria", 243: "Bishamon", 244: "Titan", 245: "Shikome",
    246: "Hippou", 247: "Catoblep", 248: "Osiris", 249: "Borbo", 250: "Amateras",
    251: "SeitenTs", 252: "Chernobg", 253: "Shuu", 254: "Scathach", 255: "Armaiti",
    256: "P.Athena", 257: "Kartikey", 258: "Kotoshir", 259: "Vritra", 260: "Orochi",
    261: "Omphalos", 262: "Gremlin", 263: "Murasaki", 264: "Fafnir", 265: "Inti",
    266: "Gnome", 267: "Tiamat", 268: "Titania", 269: "Ixtab", 270: "Unicorn",
    271: "Nagasune", 272: "Hi-Pixie", 273: "Ghede", 274: "Wimpe", 275: "Manitou",
    276: "Quicksil", 277: "OrgonGh", 278: "Futotama", 279: "Xiezhi", 280: "Arahabak",
    281: "Shokuin", 282: "Dionysus", 283: "Mishaguj", 284: "Gabriel", 285: "Heimdall",
    286: "Ishtar", 287: "Aerophnt", 288: "Cerberus", 289: "Mikiya", 290: "Astaroth",
    291: "Marsm", 292: "PGargant", 293: "Soldier", 294: "Ocelot", 295: "Surt",
    296: "Tenaga", 297: "Knocker", 298: "Yamawaro", 299: "Waxwork", 300: "Yoshitsn",
    301: "Zelalonz", 302: "Putz", 303: "Mara", 304: "Bifrons", 305: "Myrmecol",
    306: "Mot", 307: "Snappy", 308: "Nergal", 309: "D.Hannya", 310: "Poltergt",
    311: "RahmJerg", 312: "TurboGr", 313: "Churel", 314: "NightStk", 315: "SpeedDmn",
    316: "Zhen", 317: "Camazotz", 318: "Skogsra", 319: "Rakshasa", 320: "Lucifuge",
    321: "Mithras", 322: "Naga", 323: "Melchom", 324: "Camphre", 325: "Kuda",
    326: "LaLlorna", 327: "Spriggan", 328: "Kijimuna", 329: "Kabuso", 330: "Koropok",
    331: "Nisroch", 332: "Beelzebb", 333: "Lucifer", 334: "Pazuzu", 335: "Otogo",
    336: "Agathion", 337: "Bes", 338: "Apis", 339: "Oliver", 340: "Vulcanus",
    341: "Maui", 342: "Apsaras", 343: "FrostHd", 344: "Gun 5P", 345: "MGun 4P",
    346: "NekoBaz", 347: "MistJar", 348: "Scapegoat"[:8], 349: "BronzMir", 350: "YataMirr",
    351: "Gjallarh", 352: "DeathRol", 353: "PhiloStn", 354: "Shienko", 355: "Gleipnir",
    356: "Ambrosia", 357: "LifeTali", 358: "COMPVir", 359: "Kagutsuc", 360: "DthScyth",
    361: "GarryBeg", 362: "Lugei", 363: "Horawaka", 364: "Macha", 365: "Roychek",
    366: "Shax", 367: "Kaimei", 368: "Seigyuka", 369: "Hinoenma", 370: "Gargant0",
    371: "Sandlphn", 372: "CuChulnn", 373: "Throne", 374: "Lilith", 375: "K.Frost",
    376: "NantoSei", 377: "Abraxas", 378: "Victor", 379: "Garuda", 380: "Kantei",
    381: "Kali", 382: "Tengu", 383: "Vouivre", 384: "Prushki", 385: "Anzu",
    386: "Es", 387: "Grendel", 388: "Vetala", 389: "Ghoul", 390: "Baal",
    391: "Norn", 392: "Israfel", 393: "Suzaku", 394: "Kresnik", 395: "Hachidai",
    396: "Seioubo", 397: "Marici", 398: "Hagene", 399: "Ananta", 400: "DBBuster",
    401: "Peri", 402: "Ourobors", 403: "Rama", 404: "Raryouoh", 405: "Human-2",
    406: "Paimon", 407: "Seere", 408: "Kadokura", 409: "Ikusa", 410: "Shemhaza",
    411: "Shadow", 412: "Azrael", 413: "JeanValj", 414: "Ictinike", 415: "NekoShog",
    416: "Fereydun", 417: "Yasomagt", 418: "Gargant8", 419: "Gargant", 420: "Hokuto",
    421: "Hariti", 422: "Sekhmet", 423: "Botis", 424: "Dakini", 425: "Thanatos",
    426: "Gashadok", 427: "ShikiOuj", 428: "Demiurge", 429: "Virochan", 430: "Murmur",
    431: "Hermes", 432: "Indra", 433: "Arianrhd", 434: "Zafkiel", 435: "Durga",
    436: "Minakata", 437: "Hecatonc", 438: "Barbatos", 439: "Attis", 440: "Aramisk",
    441: "Toubyou", 442: "UkanoMit", 443: "Triglav", 444: "Odin", 445: "Sedna",
    446: "Striges", 447: "MilkFrst", 448: "BerryFr", 449: "LemonFr", 450: "MelonFr",
    451: "B.Hawaii", 452: "Bead", 453: "Hamaya", 454: "Shikigmi", 455: "Chinkai",
    456: "KinjuTal", 457: "Kuchinaw", 458: "Yatsuka", 459: "Murakumo", 460: "PixieKnf",
    461: "Poison", 462: "YakshaMk", 463: "EibonBk", 464: "Copernic", 465: "Sapphire",
    466: "Emerald", 467: "StarSand", 468: "DemonHse", 469: "BlkGoat", 470: "IronShld",
    471: "LionShld", 472: "Rosary", 473: "MurdrMsk", 474: "ZirionGn", 475: "Necronom",
    476: "R'lyeh", 477: "WaywrdBm", 478: "FateBomb", 479: "MedusaHd", 480: "Kurikara",
    481: "Zankan", 482: "DolyKadm", 484: "Draoh", 485: "Midori", 486: "Taizo",
    487: "PC", 488: "Oda", 489: "Tsutomu", 490: "Yukihiko", 491: "Takeshi",
    492: "Aki", 493: "Reika", 494: "Takuya", 495: "Sakura", 496: "Specter",
    497: "Maki", 498: "Carleco", 499: "Kojii", 500: "Hamamuu", 501: "Hiro",
    502: "George", 503: "Igarashi", 504: "Michael", 505: "Mayumi", 506: "Satoshi",
    507: "Sakamoto", 508: "Shizuka", 509: "Miho", 510: "Kurosawa", 511: "Rika",
    514: "Hikuzo", 515: "Sebas", 516: "MSX", 517: "Z80", 518: "X68",
    519: "M.Drake", 520: "Reiko", 521: "J.Frost", 522: "Nekomata", 523: "Alraune",
    524: "Heket", 525: "Parvati", 526: "Sandman", 527: "Anubis", 528: "Nisroch",
    529: "PyroJack", 530: "Snappy", 531: "Cerberus", 532: "Acamanto", 533: "Berserk",
    534: "Yatagara", 535: "K.Frost", 536: "D.Hannya", 537: "Doppelg", 538: "Ahriman",
    539: "Hanako", 540: "P.Athena", 541: "Pazuzu", 542: "SeitenTs", 543: "Juggler",
}


def main() -> None:
    raw = json.loads(Path("dumps/cards_and_demons.json").read_text(encoding="utf-8"))
    out = []
    for r in raw:
        rid = r["id"]
        en = NAMES_BY_ID.get(rid, "")
        if len(en) > 8:
            raise ValueError(f"ID {rid} ({en}) exceeds 8 bytes: {len(en)}")
        out.append(
            {
                "id": rid,
                "name_offset": r["name_offset"],
                "max_name_bytes": 8,
                "jp": r["name_jp"],
                "en": en,
            }
        )
    Path("translation/cards_en.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Wrote {len(out)} card/demon/summoner translations to translation/cards_en.json")


if __name__ == "__main__":
    main()
