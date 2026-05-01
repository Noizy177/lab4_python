import os
import struct


TAG_SIZE = 128
TAG_FORMAT = "3s30s30s30s4s28sBBB"


def decode_text(data):
    return data.split(b"\x00", 1)[0].decode("latin-1", errors="ignore").strip()


def encode_text(text, size):
    data = text.encode("latin-1", errors="ignore")[:size]
    data += b"\x00" * (size - len(data))
    return data


def read_id3v1_tag(file_path):
    file_size = os.path.getsize(file_path)

    if file_size < TAG_SIZE:
        return None, None

    with open(file_path, "rb") as f:
        f.seek(-TAG_SIZE, os.SEEK_END)
        raw_tag = f.read(TAG_SIZE)

    if raw_tag[:3] != b"TAG":
        return None, None

    parts = struct.unpack(TAG_FORMAT, raw_tag)

    tag_info = {
        "title": decode_text(parts[1]),
        "artist": decode_text(parts[2]),
        "album": decode_text(parts[3]),
        "year": decode_text(parts[4]),
        "comment": decode_text(parts[5]),
        "zero_byte": parts[6],
        "track": parts[7],
        "genre": parts[8]
    }

    return tag_info, raw_tag


def write_id3v1_tag(file_path, tag_info):
    raw_tag = struct.pack(
        TAG_FORMAT,
        b"TAG",
        encode_text(tag_info["title"], 30),
        encode_text(tag_info["artist"], 30),
        encode_text(tag_info["album"], 30),
        encode_text(tag_info["year"], 4),
        encode_text(tag_info["comment"], 28),
        0,
        tag_info["track"],
        tag_info["genre"]
    )

    with open(file_path, "r+b") as f:
        f.seek(-TAG_SIZE, os.SEEK_END)
        old_data = f.read(TAG_SIZE)

        if old_data[:3] == b"TAG":
            f.seek(-TAG_SIZE, os.SEEK_END)
            f.write(raw_tag)
        else:
            f.seek(0, os.SEEK_END)
            f.write(raw_tag)


def make_hex_dump(raw_data):
    result = []

    for byte in raw_data:
        result.append("{:02X}".format(byte))

    return " ".join(result)


def process_folder(folder_path, genre_number, show_dump):
    if not os.path.exists(folder_path):
        print("Папка не найдена")
        return

    if not os.path.isdir(folder_path):
        print("Указан не каталог")
        return

    files = os.listdir(folder_path)
    track_number = 1

    for file_name in files:
        if not file_name.lower().endswith(".mp3"):
            continue

        full_path = os.path.join(folder_path, file_name)

        tag_info, raw_tag = read_id3v1_tag(full_path)

        if tag_info is None:
            print("Файл " + file_name + " - тег ID3v1 не найден")
            continue

        changed = False

        if tag_info["track"] == 0:
            tag_info["track"] = track_number
            changed = True

        if tag_info["genre"] == 255:
            tag_info["genre"] = genre_number
            changed = True

        if changed:
            write_id3v1_tag(full_path, tag_info)
            tag_info, raw_tag = read_id3v1_tag(full_path)

        print("[" + tag_info["artist"] + "] - [" + tag_info["title"] + "] - [" + tag_info["album"] + "]")

        if show_dump:
            print(make_hex_dump(raw_tag))

        track_number += 1


def run_task1():
    base_folder = os.path.join(os.path.dirname(__file__), "data", "mp3_test")

    genre_number = 17
    show_dump = True

    print()
    print("Задание 1")
    print("Каталог:", base_folder)
    print("Жанр:", genre_number)
    print("Hex dump:", show_dump)
    print()

    process_folder(base_folder, genre_number, show_dump)