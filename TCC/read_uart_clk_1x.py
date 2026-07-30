75% de armazenamento usado … 
Se você atingir o limite, não poderá criar, editar ou fazer upload de arquivos. Aproveite 30 GB de armazenamento pagando R$ 0 por 1 mês R$ 4,50.

from pathlib import Path
import re
import pandas as pd
import matplotlib.pyplot as plt

src = Path("pattern.txt")

BAUD = 125000
SAMPLE_US = 1
MAX_BYTES = 50

inicio = 0
fim = 120

text = src.read_text(errors="ignore")

rows = []
for line in text.splitlines():
    m = re.match(r"\s*(\d+)\s+([0-9A-Fa-f]+)\s*$", line)
    if m:
        idx, bus1 = m.groups()
        rows.append((int(idx), int(bus1, 16)))

df = pd.DataFrame(rows, columns=["sample", "TX"])

if df.empty:
    raise RuntimeError("Nenhuma amostra encontrada. O formato do arquivo não bate com o parser.")

decoded = []

bit_time_us = 1_000_000 / BAUD
samples_per_bit = bit_time_us / SAMPLE_US

def sample_bit(pos_float):
    idx = int(round(pos_float))
    if idx < 0 or idx >= len(df):
        return None, None
    return int(df.iloc[idx]["TX"]), idx

def uart_char(val):
    if val == 0x0D:
        return r"\r"
    elif val == 0x0A:
        return r"\n"
    elif 32 <= val <= 126:
        return chr(val)
    else:
        return "."

search_start = 0
frame = 0

while frame < MAX_BYTES:
    start_idx = None

    if search_start == 0 and len(df) > 0 and int(df.iloc[0]["TX"]) == 0:
        start_idx = 0
    else:
        for i in range(max(1, search_start), len(df)):
            if int(df.iloc[i - 1]["TX"]) == 1 and int(df.iloc[i]["TX"]) == 0:
                start_idx = i
                break

    if start_idx is None:
        break

    start_mid, start_mid_idx = sample_bit(start_idx + 0.5 * samples_per_bit)

    if start_mid is None:
        break

    if start_mid != 0:
        search_start = start_idx + 1
        continue

    bits = []
    bit_sample_indices = []
    ok = True

    for b in range(8):
        pos = start_idx + (1.5 + b) * samples_per_bit
        bit, idx = sample_bit(pos)

        if bit is None:
            ok = False
            break

        bits.append(bit)
        bit_sample_indices.append(idx)

    if not ok:
        break

    stop_bit, stop_idx = sample_bit(start_idx + 9.5 * samples_per_bit)

    if stop_bit is None:
        break

    byte_val = 0
    for b, bit in enumerate(bits):
        byte_val |= bit << b

    decoded.append({
        "frame": frame,
        "start_marker": int(df.iloc[start_idx]["sample"]),
        "bits_lsb": bits,
        "hex": f"0x{byte_val:02X}",
        "dec": str(byte_val),
        "ascii": uart_char(byte_val),
        "byte_val": byte_val,
        "stop": stop_bit,
        "bit_sample_indices": bit_sample_indices,
        "x0": int(df.iloc[start_idx]["sample"]),
        "x1": int(df.iloc[stop_idx]["sample"]) if stop_idx is not None else int(df.iloc[start_idx]["sample"]),
    })

    frame += 1
    search_start = int(start_idx + 9.0 * samples_per_bit)

for d in decoded[:20]:
    bits_lsb = "".join(map(str, d["bits_lsb"]))
    bits_normal = format(d["byte_val"], "08b")

    print(
        f"frame {d['frame']:02d}: "
        f"LSB={bits_lsb}  "
        f"BIN={bits_normal}  "
        f"HEX={d['hex']}  "
        f"DEC={d['dec']}  "
        f"ASCII={d['ascii']}  "
        f"STOP={d['stop']}"
    )

hex_msg = " ".join(f"{d['byte_val']:02X}" for d in decoded)
ascii_msg = "".join(d["ascii"] for d in decoded)

print()
print("Mensagem HEX  :", hex_msg)
print("Mensagem ASCII:", ascii_msg)
print(f"Amostras por bit:  {samples_per_bit:.2f}")
print(f"Amostras por byte: {samples_per_bit * 10:.2f}")

view = df.iloc[inicio:fim].copy()

if view.empty:
    raise RuntimeError("A janela do gráfico está vazia. Ajuste inicio/fim.")

BUS_HEX_Y = 5.0
BUS_ASCII_Y = 6.2

plt.figure(figsize=(18, 7))

plt.step(view["sample"], view["TX"] + 2, where="post", linewidth=2)
plt.hlines(2, view["sample"].min(), view["sample"].max(), linewidth=0.7)
plt.text(view["sample"].min() - 2, 2.5, "TX", va="center", ha="right", fontsize=11)

for x in view["sample"]:
    plt.axvline(x, linewidth=0.3, alpha=0.18)

for d in decoded:
    x0 = d["x0"]
    x1 = d["x1"]
    center = (x0 + x1) / 2

    if view["sample"].min() <= center <= view["sample"].max():
        plt.hlines(BUS_HEX_Y, x0, x1, linewidth=2.2)
        plt.text(center, BUS_HEX_Y + 0.15, d["hex"], ha="center", va="bottom", fontsize=11)

        plt.hlines(BUS_ASCII_Y, x0, x1, linewidth=1.6)
        plt.text(center, BUS_ASCII_Y + 0.10, d["ascii"], ha="center", va="bottom", fontsize=11)

        for idx_bit in d["bit_sample_indices"]:
            if view["sample"].min() <= idx_bit <= view["sample"].max():
                plt.plot(idx_bit, df.iloc[idx_bit]["TX"] + 2, marker="o", markersize=4)

        plt.axvline(x0, linewidth=0.8, linestyle="--")

plt.text(view["sample"].min() - 2, BUS_HEX_Y, "BUS_HEX", va="center", ha="right", fontsize=11)
plt.text(view["sample"].min() - 2, BUS_ASCII_Y, "BUS_ASCII", va="center", ha="right", fontsize=11)

plt.yticks([])
plt.xlabel("Amostra")
plt.title(
    f"UART Pattern — BUS em HEX e ASCII | {BAUD} baud | {SAMPLE_US} us/amostra\n"
    f"Mensagem decodificada: {ascii_msg}"
)
plt.xlim(view["sample"].min(), view["sample"].max())
plt.ylim(0, 7.5)
plt.tight_layout()
plt.show()


