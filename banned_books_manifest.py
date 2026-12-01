"""Hand-checked data for import_banned_books.py.

GUTENBERG maps a banned book (its title on Wikipedia's list) to Project Gutenberg ebook
numbers. Every match was checked by hand: whole work rather than one volume or an abridged
edition. All are public domain in the United States.

  en:   English text (the original, or a translation when `lang` is another language)
  orig: the original-language text, when Gutenberg has it
  lang: the language the book was written in
"""

GUTENBERG = {
    "A Farewell to Arms": dict(en=[75201], lang="English"),
    "A Short History of the World": dict(en=[35461], lang="English"),
    "Alice's Adventures in Wonderland": dict(en=[11], lang="English"),
    "All Quiet on the Western Front": dict(en=[75011], lang="German"),
    "Areopagitica": dict(en=[608], lang="English"),
    "Auf Der Universität": dict(orig=[8895], lang="German"),
    "Candide": dict(en=[19942], orig=[4650], lang="French"),
    "Droll Stories": dict(en=[13260], lang="French"),
    "Elmer Gantry": dict(en=[72609], lang="English"),
    "Fanny Hill or Memoirs of a Woman of Pleasure": dict(en=[25305], lang="English"),
    "Frankenstein": dict(en=[84], lang="English"),
    "Ivanhoe": dict(en=[82], lang="English"),
    "Jane Eyre": dict(en=[1260], lang="English"),
    "Lady Chatterley's Lover": dict(en=[73144], lang="English"),
    "Little Black Sambo": dict(en=[17824], lang="English"),
    "Looking Backward": dict(en=[624], lang="English"),
    "Lysistrata": dict(en=[7700], lang="Ancient Greek"),
    "Married Love": dict(en=[47501], lang="English"),
    "Noli Me Tángere": dict(en=[6737], orig=[47584], lang="Spanish"),
    "Oliver Twist": dict(en=[730], lang="English"),
    "Origin of Family, Private Property and State": dict(en=[33111], lang="German"),
    "Rights of Man": dict(en=[3742], lang="English"),   # Paine's "Writings, Volume 2" is entirely Rights of Man
    "The Communist Manifesto": dict(en=[61], lang="German"),
    "The Decameron": dict(en=[23700], lang="Italian"),
    "The Iron Heel": dict(en=[1164], lang="English"),
    "The Jungle": dict(en=[140], lang="English"),
    "The Outline of History": dict(en=[45368], lang="English"),
    "The Sorrows of Young Werther": dict(en=[2527], orig=[2407, 2408], lang="German"),
    "The Straits Impregnable": dict(en=[60875], lang="English"),
    "The Well of Loneliness": dict(en=[73042], lang="English"),
    "Ulysses": dict(en=[4300], lang="English"),
    "Uncle Tom's Cabin": dict(en=[203], lang="English"),
}

# Wikipedia section headings -> (country name in our database, region)
COUNTRY_HEADINGS = {
    "Weimar Republic (1918–1933)": ("Weimar Republic", "Europe"),
    "Nazi Germany (1933–1945)": ("Nazi Germany", "Europe"),
    "East Germany (1949–1990)": ("East Germany", "Europe"),
    "West Germany (1949–1990) and Germany (1990–present)": ("Germany", "Europe"),
    "Joseon (1392-1897)": ("Joseon", "Asia-Pacific"),
    "Korea under Japanese rule (1910-1945)": ("Korea under Japanese rule", "Asia-Pacific"),
    "North Korea (1948-)": ("North Korea", "Asia-Pacific"),
    "South Korea (1948-)": ("South Korea", "Asia-Pacific"),
    "Czechoslovakia": ("Czechoslovakia", "Europe"),
    "Yugoslavia": ("Yugoslavia", "Europe"),
    "Papal States": ("Papal States", "Europe"),
    "Roman Empire": ("Roman Empire", "Europe"),
}

# Wikidata's language names -> ours
LANGUAGE_NAMES = {
    "British English": "English", "American English": "English", "Philippine Spanish": "Spanish",
    "Bangla": "Bengali", "Riksmål": "Norwegian", "medieval Italian": "Italian",
    "Classical Chinese": "Chinese", "Standard Chinese": "Chinese", "Mandarin": "Chinese",
    "Quranic Arabic": "Arabic",
}

# (family, script) for languages that may appear
LANGUAGES = {
    "English": ("Indo-European", "Latin"), "German": ("Indo-European", "Latin"),
    "French": ("Indo-European", "Latin"), "Spanish": ("Indo-European", "Latin"),
    "Italian": ("Indo-European", "Latin"), "Portuguese": ("Indo-European", "Latin"),
    "Dutch": ("Indo-European", "Latin"), "Danish": ("Indo-European", "Latin"),
    "Norwegian": ("Indo-European", "Latin"), "Swedish": ("Indo-European", "Latin"),
    "Polish": ("Indo-European", "Latin"), "Czech": ("Indo-European", "Latin"),
    "Russian": ("Indo-European", "Cyrillic"), "Ukrainian": ("Indo-European", "Cyrillic"),
    "Serbian": ("Indo-European", "Cyrillic"), "Belarusian": ("Indo-European", "Cyrillic"),
    "Ancient Greek": ("Indo-European", "Greek"), "Armenian": ("Indo-European", "Armenian"),
    "Persian": ("Indo-European", "Arabic"), "Urdu": ("Indo-European", "Arabic"),
    "Hindi": ("Indo-European", "Devanagari"), "Bengali": ("Indo-European", "Bengali"),
    "Punjabi": ("Indo-European", "Gurmukhi"), "Malayalam": ("Dravidian", "Malayalam"),
    "Arabic": ("Afroasiatic", "Arabic"), "Hebrew": ("Afroasiatic", "Hebrew"),
    "Turkish": ("Turkic", "Latin"), "Chinese": ("Sino-Tibetan", "Han characters"),
    "Japanese": ("Japonic", "Kanji/Kana"), "Korean": ("Koreanic", "Hangul"),
    "Vietnamese": ("Austroasiatic", "Latin"), "Tagalog": ("Austronesian", "Latin"),
    "Indonesian": ("Austronesian", "Latin"), "Malay": ("Austronesian", "Latin"),
    "Albanian": ("Indo-European", "Latin"), "Thai": ("Kra-Dai", "Thai"),
    "Burmese": ("Sino-Tibetan", "Burmese"), "Tigrinya": ("Afroasiatic", "Ge'ez"),
}
