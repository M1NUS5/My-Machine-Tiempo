import re
import unicodedata

PROFESIONES = [
    {
        "palabras": {"bombero": "m", "bombera": "f", "apagar incendios": None, "apagar fuegos": None, "apagar el fuego": None},
        "nombre": ("bombero", "bombera"),
        "prompt": "firefighter wearing a yellow and black turnout coat and a firefighter helmet, red fire truck and fire station in the background",
    },
    {
        "palabras": {"doctor": "m", "doctora": "f", "medico": "m", "medica": "f", "curar personas": None, "curar gente": None},
        "nombre": ("doctor", "doctora"),
        "prompt": "medical doctor wearing a white coat with a stethoscope around the neck, modern hospital corridor in the background",
    },
    {
        "palabras": {"cirujano": "m", "cirujana": "f"},
        "nombre": ("cirujano", "cirujana"),
        "prompt": "surgeon wearing blue surgical scrubs and a surgical cap, operating room with surgical lights in the background",
    },
    {
        "palabras": {"pediatra": None, "doctor de ninos": "m", "doctora de ninos": "f"},
        "nombre": ("pediatra", "pediatra"),
        "prompt": "pediatrician wearing a white coat with a stethoscope, colorful children's clinic in the background",
    },
    {
        "palabras": {"enfermero": "m", "enfermera": "f"},
        "nombre": ("enfermero", "enfermera"),
        "prompt": "nurse wearing light blue medical scrubs with a stethoscope, hospital ward in the background",
    },
    {
        "palabras": {"veterinario": "m", "veterinaria": "f", "doctor de animales": "m", "doctora de animales": "f", "curar animales": None, "cuidar animales": None},
        "nombre": ("veterinario", "veterinaria"),
        "prompt": "veterinarian wearing a white coat and holding a cute puppy, veterinary clinic in the background",
    },
    {
        "palabras": {"dentista": None, "doctor de dientes": "m", "doctora de dientes": "f"},
        "nombre": ("dentista", "dentista"),
        "prompt": "dentist wearing a white coat, modern dental office with a dental chair in the background",
    },
    {
        "palabras": {"psicologo": "m", "psicologa": "f"},
        "nombre": ("psicólogo", "psicóloga"),
        "prompt": "psychologist wearing smart casual clothes, cozy office with bookshelves and plants in the background",
    },
    {
        "palabras": {"policia": None, "oficial de policia": None, "policias": None},
        "nombre": ("policía", "policía"),
        "prompt": "police officer wearing a navy blue police uniform with a badge and a police cap, police car in the background",
    },
    {
        "palabras": {"detective": None, "investigador": "m", "investigadora": "f"},
        "nombre": ("detective", "detective"),
        "prompt": "detective wearing a beige trench coat, holding a magnifying glass, city street at night in the background",
    },
    {
        "palabras": {"soldado": None, "militar": None},
        "nombre": ("militar", "militar"),
        "prompt": "military officer wearing a formal dress uniform with medals, military academy courtyard in the background",
    },
    {
        "palabras": {"abogado": "m", "abogada": "f"},
        "nombre": ("abogado", "abogada"),
        "prompt": "lawyer wearing an elegant dark suit, holding legal documents, law office with law books in the background",
    },
    {
        "palabras": {"juez": "m", "jueza": "f"},
        "nombre": ("juez", "jueza"),
        "prompt": "judge wearing a black judicial robe, holding a gavel, courtroom in the background",
    },
    {
        "palabras": {"presidente": "m", "presidenta": "f"},
        "nombre": ("presidente", "presidenta"),
        "prompt": "president wearing an elegant formal suit, standing at a podium with microphones, grand government hall in the background",
    },
    {
        "palabras": {"maestro": "m", "maestra": "f", "profesor": "m", "profesora": "f", "profe": None, "dar clases": None},
        "nombre": ("maestro", "maestra"),
        "prompt": "school teacher wearing smart casual clothes, holding a book, bright classroom with a chalkboard in the background",
    },
    {
        "palabras": {"cientifico": "m", "cientifica": "f", "quimico": "m", "quimica": "f"},
        "nombre": ("científico", "científica"),
        "prompt": "scientist wearing a white lab coat and safety glasses, holding a test tube, modern laboratory in the background",
    },
    {
        "palabras": {"astronauta": None, "ir al espacio": None, "ir a la luna": None},
        "nombre": ("astronauta", "astronauta"),
        "prompt": "astronaut wearing a white space suit without helmet, inside a space station with planet Earth visible through the window",
    },
    {
        "palabras": {"piloto": None, "pilota": "f", "aviador": "m", "aviadora": "f", "volar aviones": None, "manejar aviones": None},
        "nombre": ("piloto", "piloto"),
        "prompt": "airline pilot wearing a pilot uniform with captain stripes and a pilot cap, airplane cockpit in the background",
    },
    {
        "palabras": {"capitan": "m", "capitana": "f", "marinero": "m", "marinera": "f", "marino": "m", "marina": "f"},
        "nombre": ("capitán de barco", "capitana de barco"),
        "prompt": "ship captain wearing a white naval uniform and captain hat, deck of a large ship on the ocean in the background",
    },
    {
        "palabras": {"ingeniero": "m", "ingeniera": "f", "constructor": "m", "constructora": "f"},
        "nombre": ("ingeniero", "ingeniera"),
        "prompt": "civil engineer wearing a white hard hat and a reflective safety vest, holding blueprints, construction site in the background",
    },
    {
        "palabras": {"mecatronico": "m", "mecatronica": "f", "ingeniero en mecatronica": "m", "ingeniera en mecatronica": "f", "ingeniero mecatronico": "m", "ingeniera mecatronica": "f", "ingeniero en robotica": "m", "ingeniera en robotica": "f", "robotica": None, "hacer robots": None, "inventor": "m", "inventora": "f"},
        "nombre": ("ingeniero en mecatrónica", "ingeniera en mecatrónica"),
        "prompt": "robotics engineer wearing safety glasses and a work shirt, working next to an industrial robot arm, high tech robotics lab in the background",
    },
    {
        "palabras": {"arquitecto": "m", "arquitecta": "f"},
        "nombre": ("arquitecto", "arquitecta"),
        "prompt": "architect wearing smart casual clothes, holding rolled blueprints, modern architecture studio with building models in the background",
    },
    {
        "palabras": {"programador": "m", "programadora": "f", "hacer videojuegos": None, "crear videojuegos": None},
        "nombre": ("programador", "programadora"),
        "prompt": "software developer wearing a casual hoodie, modern tech office with computer monitors showing code in the background",
    },
    {
        "palabras": {"youtuber": None, "streamer": None, "influencer": None, "gamer": None, "hacer videos": None, "tiktoker": None},
        "nombre": ("youtuber", "youtuber"),
        "prompt": "content creator wearing a trendy casual outfit and headphones around the neck, streaming room with a microphone and colorful led lights in the background",
    },
    {
        "palabras": {"mecanico": "m", "mecanica": "f"},
        "nombre": ("mecánico", "mecánica"),
        "prompt": "car mechanic wearing blue work overalls, holding a wrench, auto repair garage with a car in the background",
    },
    {
        "palabras": {"electricista": None},
        "nombre": ("electricista", "electricista"),
        "prompt": "electrician wearing a work uniform and a yellow hard hat, electrical panel in the background",
    },
    {
        "palabras": {"carpintero": "m", "carpintera": "f"},
        "nombre": ("carpintero", "carpintera"),
        "prompt": "carpenter wearing a work apron, wood workshop with tools and wooden furniture in the background",
    },
    {
        "palabras": {"granjero": "m", "granjera": "f", "agricultor": "m", "agricultora": "f", "ranchero": "m", "ranchera": "f", "campesino": "m", "campesina": "f"},
        "nombre": ("granjero", "granjera"),
        "prompt": "farmer wearing a plaid shirt and a straw hat, green farm field with a tractor and a barn in the background",
    },
    {
        "palabras": {"chef": None, "cocinero": "m", "cocinera": "f", "cocinar": None},
        "nombre": ("chef", "chef"),
        "prompt": "professional chef wearing a white chef jacket and a chef hat, restaurant kitchen in the background",
    },
    {
        "palabras": {"panadero": "m", "panadera": "f", "pastelero": "m", "pastelera": "f", "repostero": "m", "repostera": "f", "hacer pasteles": None},
        "nombre": ("pastelero", "pastelera"),
        "prompt": "pastry chef wearing a white apron, bakery with cakes and fresh bread in the background",
    },
    {
        "palabras": {"futbolista": None, "jugador de futbol": "m", "jugadora de futbol": "f", "portero": "m", "portera": "f", "jugar futbol": None},
        "nombre": ("futbolista", "futbolista"),
        "prompt": "professional soccer player wearing a team jersey, holding a soccer ball, big stadium with crowd in the background",
    },
    {
        "palabras": {"basquetbolista": None, "jugador de basquetbol": "m", "jugadora de basquetbol": "f", "jugador de basquet": "m", "jugadora de basquet": "f", "basquetbol": None},
        "nombre": ("basquetbolista", "basquetbolista"),
        "prompt": "professional basketball player wearing a team jersey, holding a basketball, indoor basketball arena in the background",
    },
    {
        "palabras": {"beisbolista": None, "jugador de beisbol": "m", "jugadora de beisbol": "f"},
        "nombre": ("beisbolista", "beisbolista"),
        "prompt": "professional baseball player wearing a team uniform and a baseball cap, holding a bat, baseball stadium in the background",
    },
    {
        "palabras": {"tenista": None},
        "nombre": ("tenista", "tenista"),
        "prompt": "professional tennis player wearing sportswear, holding a tennis racket, tennis court in the background",
    },
    {
        "palabras": {"boxeador": "m", "boxeadora": "f"},
        "nombre": ("boxeador", "boxeadora"),
        "prompt": "professional boxer wearing a boxing robe and boxing gloves, boxing ring with lights in the background",
    },
    {
        "palabras": {"nadador": "m", "nadadora": "f", "atleta": None, "corredor": "m", "corredora": "f", "ciclista": None, "gimnasta": None, "deportista": None},
        "nombre": ("atleta olímpico", "atleta olímpica"),
        "prompt": "olympic athlete wearing a national team tracksuit with a gold medal around the neck, olympic stadium in the background",
    },
    {
        "palabras": {"bailarin": "m", "bailarina": "f", "bailar": None},
        "nombre": ("bailarín", "bailarina"),
        "prompt": "professional dancer wearing an elegant dance costume, theater stage with spotlights in the background",
    },
    {
        "palabras": {"cantante": None, "cantar": None, "artista famoso": "m", "artista famosa": "f"},
        "nombre": ("cantante", "cantante"),
        "prompt": "famous singer wearing a stylish stage outfit, holding a microphone, concert stage with colorful lights and crowd in the background",
    },
    {
        "palabras": {"musico": "m", "guitarrista": None, "pianista": None, "baterista": None, "rockero": "m", "rockera": "f"},
        "nombre": ("músico", "música"),
        "prompt": "professional musician wearing a stylish outfit, holding an electric guitar, music studio in the background",
    },
    {
        "palabras": {"actor": "m", "actriz": "f"},
        "nombre": ("actor", "actriz"),
        "prompt": "famous movie actor wearing elegant formal attire, red carpet premiere with photographers in the background",
    },
    {
        "palabras": {"pintor": "m", "pintora": "f", "artista": None, "dibujante": None, "dibujar": None, "pintar": None},
        "nombre": ("artista", "artista"),
        "prompt": "painter wearing a paint stained apron, holding a paintbrush, art studio with colorful canvases in the background",
    },
    {
        "palabras": {"fotografo": "m", "fotografa": "f"},
        "nombre": ("fotógrafo", "fotógrafa"),
        "prompt": "professional photographer holding a camera, photo studio with lights in the background",
    },
    {
        "palabras": {"disenador": "m", "disenadora": "f", "modista": None, "estilista": None},
        "nombre": ("diseñador de modas", "diseñadora de modas"),
        "prompt": "fashion designer wearing a stylish outfit with a measuring tape around the neck, fashion studio with mannequins in the background",
    },
    {
        "palabras": {"periodista": None, "reportero": "m", "reportera": "f", "conductor de noticias": "m", "conductora de noticias": "f"},
        "nombre": ("periodista", "periodista"),
        "prompt": "television news reporter wearing professional attire, holding a microphone, news studio in the background",
    },
    {
        "palabras": {"paleontologo": "m", "paleontologa": "f", "dinosaurios": None, "arqueologo": "m", "arqueologa": "f"},
        "nombre": ("paleontólogo", "paleontóloga"),
        "prompt": "paleontologist wearing an explorer outfit and a wide brim hat, excavation site with dinosaur fossils in the background",
    },
    {
        "palabras": {"biologo": "m", "biologa": "f", "biologo marino": "m", "biologa marina": "f", "explorador": "m", "exploradora": "f"},
        "nombre": ("biólogo", "bióloga"),
        "prompt": "biologist wearing an explorer vest, tropical jungle with exotic plants in the background",
    },
    {
        "palabras": {"mago": "m", "maga": "f"},
        "nombre": ("mago", "maga"),
        "prompt": "stage magician wearing a black tuxedo and a top hat, holding a magic wand, theater stage with red curtains in the background",
    },
    {
        "palabras": {"superheroe": "m", "superheroina": "f", "heroe": "m", "heroina": "f"},
        "nombre": ("superhéroe", "superheroína"),
        "prompt": "superhero wearing an original colorful costume with a cape, standing on a city rooftop at sunset",
    },
    {
        "palabras": {"rey": "m", "reina": "f"},
        "nombre": ("rey", "reina"),
        "prompt": "royal monarch wearing elegant royal attire and a golden crown, grand palace hall in the background",
    },
    {
        "palabras": {"principe": "m", "princesa": "f"},
        "nombre": ("príncipe", "princesa"),
        "prompt": "young royal heir wearing an elegant royal outfit and a small golden crown, grand palace garden in the background",
    },
]

PISTA = "Quiero ser bombero. Quiero ser doctora. Quiero ser astronauta, policía, maestra, veterinario, futbolista, youtuber, chef, abogada, ingeniero, piloto, bailarina, cantante."

PISTA_GENERO = "Soy niño. Soy niña."

ARTICULOS = {"un": "m", "una": "f", "el": "m", "la": "f"}

GENEROS = {
    "f": {"nina", "ninas", "mujer", "chica", "nena", "femenino"},
    "m": {"nino", "ninos", "hombre", "chico", "nene", "masculino", "varon"},
}

NEGATIVO = (
    "child, kid, boy, girl, teenager, baby face, childish face, round childish cheeks, cartoon, anime, "
    "illustration, 3d render, deformed, bad anatomy, extra fingers, blurry, lowres, watermark, "
    "nsfw, nude, topless, bare chest, cleavage, low-cut neckline, crop top, bare midriff, revealing clothes"
)


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(letra for letra in texto if not unicodedata.combining(letra))
    texto = re.sub(r"[^a-z ]+", " ", texto)
    return " ".join(texto.split())


_PATRONES = [
    (re.compile(rf"\b{re.escape(palabra)}(?:s|es)?\b"), profesion, genero, len(palabra))
    for profesion in PROFESIONES
    for palabra, genero in profesion["palabras"].items()
]


def reconocer(texto, permitidas=None):
    limpio = normalizar(texto)
    mejor = None
    for patron, profesion, genero, largo in _PATRONES:
        if permitidas and not any(profesion is p for p in permitidas):
            continue
        hallazgo = patron.search(limpio)
        if hallazgo and (mejor is None or (hallazgo.start(), -largo) < (mejor[0], -mejor[1])):
            mejor = (hallazgo.start(), largo, profesion, genero)
    if mejor is None:
        return None, None
    genero = mejor[3]
    if genero is None:
        anterior = limpio[: mejor[0]].split()[-1:]
        genero = ARTICULOS.get(anterior[0]) if anterior else None
    return mejor[2], genero


def genero_de(texto):
    palabras = set(normalizar(texto).split())
    for genero, pistas in GENEROS.items():
        if palabras & pistas:
            return genero
    return None


def buscar(clave):
    return next((p for p in PROFESIONES if p["nombre"][0] == clave), None)


def nombre(profesion, genero):
    return profesion["nombre"][1 if genero == "f" else 0]


def alternados(lista):
    return [nombre(profesion, "f" if numero % 2 else "m") for numero, profesion in enumerate(lista)]


def enumerar(nombres):
    return nombres[0] if len(nombres) == 1 else f"{', '.join(nombres[:-1])} o {nombres[-1]}"


def pista(lista):
    return " ".join(f"Quiero ser {texto}." for texto in alternados(lista))


def rotulo(profesion):
    masculino, femenino = profesion["nombre"]
    texto = masculino if masculino == femenino else f"{masculino} / {femenino}"
    return texto[0].upper() + texto[1:]


def prompt(profesion, genero, edad):
    persona = {
        "m": f"adult man in his {edad}s, mature masculine face with light stubble",
        "f": f"adult woman in her {edad}s, mature feminine face, modestly dressed",
    }.get(genero, f"adult person in their {edad}s, mature face")
    return (
        f"photorealistic photograph of an {persona}, working as a {profesion['prompt']}, "
        "upper body portrait, looking at the camera, gentle smile, realistic skin, natural light"
    )
