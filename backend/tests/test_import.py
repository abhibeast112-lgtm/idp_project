import pytest
from PIL import Image
from sqlalchemy import select

from app.models import Ad
from scripts.import_ads import import_folder

HEADER = "file,title,category,copy_text,audience,broken\n"


def write(folder, *lines):
    Image.new("RGB", (20, 20), "blue").save(folder / "a.png")
    (folder / "ads.csv").write_text(HEADER + "".join(line + "\n" for line in lines))


def test_import_is_repeatable(session, tmp_path):
    write(tmp_path, 'a.png,One,Tech,"Hello, there",students,', "a.png,Two,Other,,,yes")
    assert import_folder(session, tmp_path) == (2, 0)
    assert import_folder(session, tmp_path) == (0, 2)
    ads = session.scalars(select(Ad).order_by(Ad.id)).all()
    assert [ad.is_gold_bad for ad in ads] == [False, True]
    assert ads[0].copy_text == "Hello, there"
    assert not any(ad.is_synthetic for ad in ads)


def test_one_bad_row_imports_nothing(session, tmp_path):
    write(tmp_path, "a.png,Good,Tech,,,", "missing.png,Bad,Cars,,,")
    with pytest.raises(ValueError, match="line 3"):
        import_folder(session, tmp_path)
    assert session.scalar(select(Ad.id)) is None
