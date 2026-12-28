import re
import sqlite3
import urllib.request
from dataclasses import dataclass
from pathlib import Path

SOURCE_COMMIT = "6602cf81d5534d193d467b0b132420cfb3bfb239"
SOURCE_URL = (
    "https://raw.githubusercontent.com/civictech-India/Indian-Law-Penal-Code-Json/"
    f"{SOURCE_COMMIT}/IndiaLaw.db"
)
DATABASE = Path(__file__).resolve().parent.parent / "data" / "IndiaLaw.db"

ACTS = {
    "IPC": "Indian Penal Code, 1860",
    "CRPC": "Code of Criminal Procedure, 1973",
    "IEA": "Indian Evidence Act, 1872",
    "CPC": "Code of Civil Procedure, 1908",
    "NIA": "Negotiable Instruments Act, 1881",
    "HMA": "Hindu Marriage Act, 1955",
    "IDA": "Indian Divorce Act, 1869",
    "MVA": "Motor Vehicles Act, 1988",
}

REPLACED_BY = {
    "IPC": "Bharatiya Nyaya Sanhita, 2023",
    "CRPC": "Bharatiya Nagarik Suraksha Sanhita, 2023",
    "IEA": "Bharatiya Sakshya Adhiniyam, 2023",
}

REPEALED = re.compile(r"^\W*(rep\b|repealed|repeal of|omitted)", re.IGNORECASE)


@dataclass(frozen=True)
class Section:
    act: str
    number: str
    title: str
    text: str

    @property
    def id(self):
        return f"{self.act}-{self.number}"


def clean_text(text):
    text = re.sub(r"\d+\[", "", text or "")
    text = re.sub(r"\d*\*{2,}", " ", text)
    text = text.replace("[", "").replace("]", "")
    text = re.sub(r"-{2,}", " - ", text)
    return re.sub(r"\s+", " ", text).strip()


def download_database(path=DATABASE):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")
        urllib.request.urlretrieve(SOURCE_URL, partial)
        partial.replace(path)
    return path


def load_sections(path=None):
    path = path or download_database()
    sections = []
    connection = sqlite3.connect(path)
    try:
        for act in ACTS:
            columns = [row[1] for row in connection.execute(f"PRAGMA table_info({act})")]
            title = "title" if "title" in columns else "section_title"
            text = "description" if "description" in columns else "section_desc"
            for number, heading, body in connection.execute(f"SELECT section, {title}, {text} FROM {act}"):
                heading, body = clean_text(heading).strip(" ."), clean_text(body)
                if not body or REPEALED.match(body) or REPEALED.match(heading):
                    continue
                sections.append(Section(act, str(number).strip(" ."), heading, body))
    finally:
        connection.close()
    return sections
