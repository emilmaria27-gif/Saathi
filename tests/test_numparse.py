import pytest

from app import numparse


@pytest.mark.parametrize("text,expected", [
    ("Ramesh 500 rupees rice credit", [500]), ("5,000", [5000]), ("₹1,200", [1200]),
    ("rs 750", [750]), ("2k", [2000]), ("1.5k", [1500]), ("five hundred", [500]),
    ("two thousand five hundred", [2500]), ("one hundred twenty", [120]),
    ("ek sau pachas", [150]), ("dedh sau", [150]), ("sade teen sau", [350]),
    ("dhai hazaar", [2500]), ("do sau", [200]), ("anjnooru", [500]),
    ("randayiram anjnooru", [2500]), ("ayiram", [1000]), ("അഞ്ഞൂറ് രൂപ", [500]),
    ("ആയിരം", [1000]), ("५००", [500]), ("one lakh", [100000]), ("500 or 5000", [500, 5000]),
    ("how do you owe", []), ("do you owe me", []), ("five", []), ("twenty", [20]),
    ("no amount here", []), ("500 500", [500]),
])
def test_extract(text, expected):
    assert numparse.extract(text) == expected


def test_tokenize_keeps_malayalam_words_whole():
    assert numparse.tokenize("രമേഷ് 500 കടം") == ["രമേഷ്", "500", "കടം"]
