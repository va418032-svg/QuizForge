"""Wikimedia Commons image riddles with attribution.

Every file page is checked before adding a new image. The first option is the
correct one; the API shuffles options before returning a question.
"""

from urllib.parse import quote

IMAGE_META = {
    "ASIMO.jpg": {
        "author": "Corsario CL",
        "license": "CC BY-SA 4.0",
    },
    "Artificial neural network.svg": {
        "author": "en:User:Cburnett",
        "license": "CC BY-SA 3.0",
    },
    "HP-HP9000-PARISC-PA7300LC-CPU-Chip 01.jpg": {
        "author": "Thomas Schanz",
        "license": "CC BY-SA 4.0",
    },
    "Wikimedia Foundation Servers-8055 14.jpg": {
        "author": "Victorgrigas",
        "license": "CC BY-SA 3.0",
    },
    "Qr Code Free.png": {
        "author": "Superplural",
        "license": "CC BY 4.0",
    },
    "Saturn during Equinox.jpg": {
        "author": "NASA / JPL / Space Science Institute",
        "license": "Public domain",
    },
    "FullMoon2010.jpg": {
        "author": "Gregory H. Revera",
        "license": "CC BY-SA 3.0",
    },
    "ESO-VLT-Laser-phot-33a-07.jpg": {
        "author": "ESO/Y. Beletsky",
        "license": "CC BY 4.0",
    },
    (
        "The Sun by the Atmospheric Imaging Assembly of NASA's Solar "
        "Dynamics Observatory - 20100819.jpg"
    ): {
        "author": "NASA/SDO (AIA)",
        "license": "Public domain",
    },
    "The Earth seen from Apollo 17.jpg": {
        "author": "NASA/Apollo 17 crew",
        "license": "Public domain",
    },
    "Clapperboard, O2 film, September 2008.jpg": {
        "author": "Mattbr",
        "license": "CC BY 2.0",
    },
    "Film reel.jpg": {
        "author": "Runner1616",
        "license": "CC BY-SA 3.0",
    },
    "16 mm Film camera.JPG": {
        "author": "Nefirious",
        "license": "CC BY 3.0",
    },
    "Lichtburg-Essen-Kinosaal-2025.jpg": {
        "author": "Tuxyso",
        "license": "CC BY-SA 4.0",
    },
    "Popcorn in a bowl.jpg": {
        "author": "Ziongarage",
        "license": "CC0",
    },
    "Human brain.jpg": {
        "author": "Erald Mecani",
        "license": "CC BY-SA 3.0",
    },
    "Neuron.svg": {
        "author": "User:Dhp1080",
        "license": "CC BY-SA 3.0",
    },
    "MRI head side.jpg": {
        "author": "en:User:TheBrain",
        "license": "CC BY-SA 3.0",
    },
    "Synapse diagram.png": {
        "author": "Dwindrim",
        "license": "CC BY-SA 1.0",
    },
    "EEG Recording Cap.jpg": {
        "author": "Chris Hope",
        "license": "CC BY 2.0",
    },
    "Great Pyramid of Giza - 20080716a.jpg": {
        "author": "Barcex",
        "license": "CC BY-SA 3.0",
    },
    "Colosseum in Rome, Italy - April 2007.jpg": {
        "author": "Diliff",
        "license": "CC BY-SA 2.5",
    },
    "Petra Jordan BW 21.JPG": {
        "author": "Berthold Werner",
        "license": "CC BY-SA 3.0",
    },
    "Machu Picchu, Peru.jpg": {
        "author": "Pedro Szekely",
        "license": "CC BY-SA 2.0",
    },
    "Terracotta Army.jpg": {
        "author": "Ondřej Žváček",
        "license": "CC BY 2.5",
    },
}

IMAGE_RIDDLES = {
    "artificial-intelligence": [
        {
            "subject": "Гуманоидный робот ASIMO",
            "file": "ASIMO.jpg",
            "reference_title": "ASIMO",
            "reference_url": "https://ru.wikipedia.org/wiki/ASIMO",
            "prompt": "Что изображено на фотографии?",
            "explanation": (
                "На фото — гуманоидный робот ASIMO, созданный компанией Honda."
            ),
            "options": [
                "Человекоподобный робот",
                "Квадрокоптер",
                "Промышленный 3D-принтер",
                "Серверная стойка",
            ],
        },
        {
            "subject": "Схема нейронной сети",
            "file": "Artificial neural network.svg",
            "reference_title": "Нейронная сеть",
            "reference_url": "https://ru.wikipedia.org/wiki/Нейронная_сеть",
            "prompt": "Какая схема изображена на картинке?",
            "explanation": (
                "На схеме — искусственная нейронная сеть из связанных "
                "узлов-нейронов."
            ),
            "options": [
                "Нейронная сеть",
                "Блок-схема алгоритма",
                "Схема реляционной базы данных",
                "Электрическая цепь",
            ],
        },
        {
            "subject": "Процессор крупным планом",
            "file": "HP-HP9000-PARISC-PA7300LC-CPU-Chip 01.jpg",
            "reference_title": "Центральный процессор",
            "reference_url": (
                "https://ru.wikipedia.org/wiki/Центральный_процессор"
            ),
            "prompt": "Какой компьютерный компонент изображён на фото?",
            "explanation": (
                "На фото — процессор HP PA-7300LC крупным планом."
            ),
            "options": [
                "Процессор",
                "Модуль оперативной памяти",
                "Жёсткий диск",
                "Блок питания",
            ],
        },
        {
            "subject": "Серверные стойки дата-центра",
            "file": "Wikimedia Foundation Servers-8055 14.jpg",
            "reference_title": "Дата-центр",
            "reference_url": "https://ru.wikipedia.org/wiki/Дата-центр",
            "prompt": "Что за помещение показано на фотографии?",
            "explanation": (
                "Серверные стойки в дата-центре Wikimedia Foundation."
            ),
            "options": [
                "Дата-центр",
                "Офис open space",
                "Научная лаборатория",
                "Склад",
            ],
        },
        {
            "subject": "QR-код",
            "file": "Qr Code Free.png",
            "reference_title": "QR-код",
            "reference_url": "https://ru.wikipedia.org/wiki/QR-код",
            "prompt": "Что изображено на картинке?",
            "explanation": (
                "QR-код кодирует ссылку или текст и считывается камерой."
            ),
            "options": [
                "QR-код",
                "Штрихкод",
                "Почтовая марка",
                "Печатная плата",
            ],
        },
    ],
    "space": [
        {
            "subject": "Сатурн и его кольца",
            "file": "Saturn during Equinox.jpg",
            "reference_title": "Сатурн",
            "reference_url": "https://ru.wikipedia.org/wiki/Сатурн",
            "prompt": "Какая планета изображена на фотографии?",
            "explanation": (
                "На снимке — Сатурн с системой колец, полученный аппаратом "
                "Cassini."
            ),
            "options": ["Сатурн", "Юпитер", "Марс", "Венера"],
        },
        {
            "subject": "Полная Луна",
            "file": "FullMoon2010.jpg",
            "reference_title": "Луна",
            "reference_url": "https://ru.wikipedia.org/wiki/Луна",
            "prompt": "Какой объект изображён на фотографии?",
            "explanation": (
                "На фото — полная Луна, единственный естественный спутник "
                "Земли."
            ),
            "options": ["Луна", "Фобос", "Европа", "Титан"],
        },
        {
            "subject": "Млечный Путь",
            "file": "ESO-VLT-Laser-phot-33a-07.jpg",
            "reference_title": "Млечный Путь",
            "reference_url": "https://ru.wikipedia.org/wiki/Млечный_Путь",
            "prompt": "Что изображено на фотографии?",
            "explanation": (
                "На снимке ESO видна полоса Млечного Пути над обсерваторией."
            ),
            "options": [
                "Млечный Путь",
                "Полярное сияние",
                "Солнечное затмение",
                "Комета",
            ],
        },
        {
            "subject": "Солнце в ультрафиолете",
            "file": (
                "The Sun by the Atmospheric Imaging Assembly of NASA's Solar "
                "Dynamics Observatory - 20100819.jpg"
            ),
            "reference_title": "Солнце",
            "reference_url": "https://ru.wikipedia.org/wiki/Солнце",
            "prompt": "Какая звезда изображена на фотографии?",
            "explanation": (
                "Снимок Солнца в ультрафиолете, полученный обсерваторией SDO."
            ),
            "options": [
                "Солнце",
                "Сириус",
                "Проксима Центавра",
                "Полярная звезда",
            ],
        },
        {
            "subject": "Земля с Apollo 17",
            "file": "The Earth seen from Apollo 17.jpg",
            "reference_title": "Земля",
            "reference_url": "https://ru.wikipedia.org/wiki/Земля",
            "prompt": "Какая планета видна на снимке из космоса?",
            "explanation": (
                "«Голубой мрамор» — снимок Земли, сделанный экипажем "
                "Apollo 17."
            ),
            "options": ["Земля", "Марс", "Венера", "Нептун"],
        },
    ],
    "cinema": [
        {
            "subject": "Кинохлопушка",
            "file": "Clapperboard, O2 film, September 2008.jpg",
            "reference_title": "Хлопушка (кинематограф)",
            "reference_url": (
                "https://ru.wikipedia.org/wiki/Хлопушка_(кинематограф)"
            ),
            "prompt": "Какой предмет изображён на фотографии?",
            "explanation": (
                "Хлопушка синхронизирует сцену и номер дубля при съёмке."
            ),
            "options": ["Хлопушка", "Монтажный стол", "Микрофон", "Софит"],
        },
        {
            "subject": "Рулон киноплёнки",
            "file": "Film reel.jpg",
            "reference_title": "Киноплёнка",
            "reference_url": "https://ru.wikipedia.org/wiki/Киноплёнка",
            "prompt": "Какой предмет показан на фотографии?",
            "explanation": (
                "На фото — рулон киноплёнки, использовавшейся в плёночном "
                "кино."
            ),
            "options": [
                "Киноплёнка",
                "Магнитная лента",
                "Грампластинка",
                "Флеш-карта",
            ],
        },
        {
            "subject": "16-мм киносъёмочная камера",
            "file": "16 mm Film camera.JPG",
            "reference_title": "Киносъёмочный аппарат",
            "reference_url": (
                "https://ru.wikipedia.org/wiki/Киносъёмочный_аппарат"
            ),
            "prompt": "Какой аппарат изображён на фотографии?",
            "explanation": "На фото — 16-мм киносъёмочная камера.",
            "options": [
                "Киносъёмочная камера",
                "Фотоаппарат",
                "Кинопроектор",
                "Сканер",
            ],
        },
        {
            "subject": "Зрительный зал кинотеатра",
            "file": "Lichtburg-Essen-Kinosaal-2025.jpg",
            "reference_title": "Кинотеатр",
            "reference_url": "https://ru.wikipedia.org/wiki/Кинотеатр",
            "prompt": "Что за зал изображён на фотографии?",
            "explanation": (
                "Зрительный зал кинотеатра Lichtburg в Эссене."
            ),
            "options": [
                "Кинозал",
                "Театральная сцена",
                "Концертный зал",
                "Стадион",
            ],
        },
        {
            "subject": "Попкорн",
            "file": "Popcorn in a bowl.jpg",
            "reference_title": "Попкорн",
            "reference_url": "https://ru.wikipedia.org/wiki/Попкорн",
            "prompt": "Какой кинотеатральный атрибут изображён?",
            "explanation": (
                "Попкорн — традиционный снек для просмотра кино."
            ),
            "options": [
                "Попкорн",
                "Чипсы",
                "Кукурузные хлопья",
                "Семечки",
            ],
        },
    ],
    "psychology": [
        {
            "subject": "Головной мозг человека",
            "file": "Human brain.jpg",
            "reference_title": "Головной мозг",
            "reference_url": "https://ru.wikipedia.org/wiki/Головной_мозг",
            "prompt": "Какой орган изображён на фотографии?",
            "explanation": "На фото — головной мозг человека.",
            "options": ["Головной мозг", "Сердце", "Печень", "Лёгкие"],
        },
        {
            "subject": "Схема нейрона",
            "file": "Neuron.svg",
            "reference_title": "Нейрон",
            "reference_url": "https://ru.wikipedia.org/wiki/Нейрон",
            "prompt": "Что изображено на схеме?",
            "explanation": (
                "Нейрон — клетка нервной системы, передающая сигналы."
            ),
            "options": [
                "Нейрон",
                "Кровеносный сосуд",
                "Мышечное волокно",
                "Костная ткань",
            ],
        },
        {
            "subject": "МРТ головного мозга",
            "file": "MRI head side.jpg",
            "reference_title": "Магнитно-резонансная томография",
            "reference_url": (
                "https://ru.wikipedia.org/wiki/Магнитно-резонансная_томография"
            ),
            "prompt": "Какое исследование показывает снимок?",
            "explanation": (
                "На снимке — МРТ головы в боковой проекции."
            ),
            "options": [
                "МРТ головного мозга",
                "Рентген грудной клетки",
                "УЗИ сердца",
                "ЭКГ",
            ],
        },
        {
            "subject": "Схема синапса",
            "file": "Synapse diagram.png",
            "reference_title": "Синапс",
            "reference_url": "https://ru.wikipedia.org/wiki/Синапс",
            "prompt": "Какая биологическая структура показана на схеме?",
            "explanation": (
                "Синапс — место передачи сигнала между нейронами."
            ),
            "options": [
                "Синапс",
                "Рефлекторная дуга",
                "ДНК",
                "Клеточная мембрана",
            ],
        },
        {
            "subject": "ЭЭГ-шапочка с электродами",
            "file": "EEG Recording Cap.jpg",
            "reference_title": "Электроэнцефалография",
            "reference_url": (
                "https://ru.wikipedia.org/wiki/Электроэнцефалография"
            ),
            "prompt": "Какой метод регистрации активности мозга показан?",
            "explanation": (
                "ЭЭГ регистрирует электрическую активность мозга с помощью "
                "электродов."
            ),
            "options": ["ЭЭГ", "МРТ", "УЗИ", "Рентген"],
        },
    ],
    "history": [
        {
            "subject": "Пирамиды Гизы",
            "file": "Great Pyramid of Giza - 20080716a.jpg",
            "reference_title": "Пирамиды Гизы",
            "reference_url": "https://ru.wikipedia.org/wiki/Пирамиды_Гизы",
            "prompt": "Какие сооружения изображены на фотографии?",
            "explanation": (
                "Пирамиды Гизы — древнеегипетские усыпальницы фараонов."
            ),
            "options": [
                "Пирамиды Гизы",
                "Зиккурат Ура",
                "Стоунхендж",
                "Колизей",
            ],
        },
        {
            "subject": "Колизей",
            "file": "Colosseum in Rome, Italy - April 2007.jpg",
            "reference_title": "Колизей",
            "reference_url": "https://ru.wikipedia.org/wiki/Колизей",
            "prompt": "Какой древний памятник изображён?",
            "explanation": (
                "Колизей — амфитеатр в Риме, открытый в 80 году н. э."
            ),
            "options": ["Колизей", "Парфенон", "Пантеон", "Акрополь"],
        },
        {
            "subject": "Петра",
            "file": "Petra Jordan BW 21.JPG",
            "reference_title": "Петра",
            "reference_url": "https://ru.wikipedia.org/wiki/Петра",
            "prompt": "Какой древний город изображён?",
            "explanation": (
                "Петра — древний город в Иордании, высеченный в скалах."
            ),
            "options": ["Петра", "Пальмира", "Баальбек", "Эфес"],
        },
        {
            "subject": "Мачу-Пикчу",
            "file": "Machu Picchu, Peru.jpg",
            "reference_title": "Мачу-Пикчу",
            "reference_url": "https://ru.wikipedia.org/wiki/Мачу-Пикчу",
            "prompt": "Какой памятник изображён?",
            "explanation": "Мачу-Пикчу — город инков в Перу.",
            "options": ["Мачу-Пикчу", "Тикаль", "Чичен-Ица", "Теотиуакан"],
        },
        {
            "subject": "Терракотовая армия",
            "file": "Terracotta Army.jpg",
            "reference_title": "Терракотовая армия",
            "reference_url": (
                "https://ru.wikipedia.org/wiki/Терракотовая_армия"
            ),
            "prompt": "Что изображено на фотографии?",
            "explanation": (
                "Терракотовая армия — погребальные статуи в гробнице Цинь "
                "Шихуанди."
            ),
            "options": [
                "Терракотовая армия",
                "Римские легионеры",
                "Глиняная посуда",
                "Скульптуры Ангкор-Вата",
            ],
        },
    ],
}


def media_url(filename: str) -> str:
    return (
        "https://commons.wikimedia.org/wiki/Special:FilePath/"
        f"{quote(filename)}?width=1200"
    )


def media_page(filename: str) -> str:
    return (
        "https://commons.wikimedia.org/wiki/File:"
        f"{quote(filename.replace(' ', '_'))}"
    )


def attribution(filename: str) -> str:
    meta = IMAGE_META.get(filename, {})
    author = meta.get("author") or "автор не указан"
    license_name = meta.get("license") or "лицензия указана на странице файла"
    return f"{author} · {license_name} · Wikimedia Commons"


for _riddles in IMAGE_RIDDLES.values():
    for _index, _riddle in enumerate(_riddles):
        _riddle.setdefault("difficulty", _index + 1)
        _riddle["attribution"] = attribution(_riddle["file"])
