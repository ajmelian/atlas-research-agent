from __future__ import annotations

import stat
import zipfile

import pytest

from atlas.security.path_guard import (
    PathSecurityError,
    ensure_within,
    extract_zip,
    safe_filename,
    validate_zip_entries,
)


def test_safe_filename_strips_paths_and_bad_characters() -> None:
    assert safe_filename("../../etc/passwd") == "passwd"
    assert safe_filename("C:\\Windows\\evil.png") == "evil.png"
    assert safe_filename("..") == "file"
    assert safe_filename("report final?.pdf") == "report final_.pdf"
    assert "/" not in safe_filename("a/b/c.txt")


def test_ensure_within_rejects_escapes_and_absolute(tmp_path) -> None:
    workspace = tmp_path / "ws"
    assert ensure_within(workspace, "sub/file.txt") == (workspace / "sub" / "file.txt").resolve()
    for bad in ("../secret.txt", "a/../../secret.txt", "/etc/passwd"):
        with pytest.raises(PathSecurityError):
            ensure_within(workspace, bad)


def test_ensure_within_rejects_symlinks(tmp_path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret")
    link = workspace / "link.txt"
    link.symlink_to(outside)
    with pytest.raises(PathSecurityError):
        ensure_within(workspace, "link.txt")


def _make_zip(path, entries: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)


def test_valid_zip_list_and_extract(tmp_path) -> None:
    archive = tmp_path / "ok.zip"
    _make_zip(archive, {"a.txt": b"hello", "sub/b.txt": b"world"})
    with zipfile.ZipFile(archive) as zf:
        members = validate_zip_entries(zf, max_entries=10, max_uncompressed_bytes=1000, max_ratio=1000)
    assert [member.name for member in members] == ["a.txt", "sub/b.txt"]
    written = extract_zip(archive, tmp_path / "out", max_entries=10, max_uncompressed_bytes=1000, max_ratio=1000)
    assert {path.relative_to(tmp_path / "out").as_posix() for path in written} == {"a.txt", "sub/b.txt"}
    assert (tmp_path / "out" / "sub" / "b.txt").read_bytes() == b"world"


@pytest.mark.parametrize("evil_name", ["../evil.txt", "a/../../evil.txt", "/tmp/evil.txt", "..\\evil.txt"])
def test_zip_slip_is_rejected(tmp_path, evil_name: str) -> None:
    archive = tmp_path / "evil.zip"
    _make_zip(archive, {"ok.txt": b"ok", evil_name: b"evil"})
    with pytest.raises(PathSecurityError):
        extract_zip(archive, tmp_path / "out")
    assert not (tmp_path / "evil.txt").exists()
    assert not (tmp_path / "out" / "ok.txt").exists()  # validation happens before writing


def test_zip_symlink_entry_is_rejected(tmp_path) -> None:
    archive = tmp_path / "symlink.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        info = zipfile.ZipInfo("link")
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(info, "/etc/passwd")
    with pytest.raises(PathSecurityError, match="Enlace simbólico"):
        extract_zip(archive, tmp_path / "out")


def test_zip_encrypted_entry_is_rejected(tmp_path) -> None:
    archive = tmp_path / "enc.zip"
    _make_zip(archive, {"a.txt": b"data"})

    class FakeZip:
        def infolist(self):
            with zipfile.ZipFile(archive) as real:
                infos = real.infolist()
            for info in infos:
                info.flag_bits |= 0x1
            return infos

    with pytest.raises(PathSecurityError, match="cifradas"):
        validate_zip_entries(FakeZip(), max_entries=10, max_uncompressed_bytes=1000, max_ratio=1000)  # type: ignore[arg-type]


def test_zip_bomb_ratio_and_entry_count(tmp_path) -> None:
    archive = tmp_path / "bomb.zip"
    _make_zip(archive, {"zeros.txt": b"0" * 200_000})
    with pytest.raises(PathSecurityError):
        extract_zip(archive, tmp_path / "out", max_uncompressed_bytes=10_000_000, max_ratio=10)
    many = tmp_path / "many.zip"
    _make_zip(many, {f"f{i}.txt": b"x" for i in range(5)})
    with pytest.raises(PathSecurityError, match="entradas"):
        extract_zip(many, tmp_path / "out2", max_entries=3)
