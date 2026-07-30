from pathlib import Path
import re
import pandas as pd
import matplotlib.pyplot as plt

# ==========================================
# CONFIGURAÇÃO
# ==========================================

src = Path("uart0soc_clean.txt")

BAUD = 115200

inicio_us = -20
fim_us = 280

# ==========================================
# LEITURA DO ARQUIVO
# ==========================================

text = src.read_text(errors="ignore")

rows = []

for line in text.splitlines():

    m = re.match(
        r"\s*(-?\d+)\s+([0-9A-Fa-f]+)\s+(-?[0-9.]+)\s+([mun]?s)",
        line
    )

    if m:

        sample, tx, time_val, unit = m.groups()

        time_val = float(time_val)

        if unit == "s":
            time_us = time_val * 1_000_000

        elif unit == "ms":
            time_us = time_val * 1_000

        elif unit == "us":
            time_us = time_val

        elif unit == "ns":
            time_us = time_val / 1000

        else:
            continue

        rows.append({
            "sample": int(sample),
            "TX": int(tx, 16),
            "time_us": time_us
        })

df = pd.DataFrame(rows)

if df.empty:
    raise RuntimeError("Nenhum dado válido encontrado.")

print(df.head())
print("Total:", len(df))

# ==========================================
# DETECTAR TRANSIÇÕES
# ==========================================

transitions = []

for i in range(1, len(df)):

    prev_tx = int(df.iloc[i - 1]["TX"])
    curr_tx = int(df.iloc[i]["TX"])

    if prev_tx != curr_tx:

        transitions.append({
            "sample": int(df.iloc[i]["sample"]),
            "time_us": float(df.iloc[i]["time_us"]),
            "from": prev_tx,
            "to": curr_tx
        })

print("Total de transições:", len(transitions))

for t in transitions[:20]:
    print(t)

# ==========================================
# DECODIFICADOR UART
# ==========================================

BIT_TIME_US = 1_000_000 / BAUD

decoded = []

def sample_tx_at(time_us):

    idx = (df["time_us"] - time_us).abs().idxmin()

    return int(df.loc[idx]["TX"])

for t in transitions:

    # START BIT = 1 -> 0
    if t["from"] == 1 and t["to"] == 0:

        start_time = t["time_us"]

        bits = []

        # 8 bits UART
        for b in range(8):

            sample_time = start_time + (1.5 + b) * BIT_TIME_US

            bit = sample_tx_at(sample_time)

            bits.append(bit)

        # reconstruir byte LSB-first
        byte_val = 0

        for b, bit in enumerate(bits):
            byte_val |= (bit << b)

        # ASCII
        if 32 <= byte_val <= 126:
            char = chr(byte_val)
        else:
            char = "."

        decoded.append({
            "time": start_time,
            "bits": bits,
            "byte": byte_val,
            "hex": f"0x{byte_val:02X}",
            "char": char
        })

# ==========================================
# PRINT UART
# ==========================================

print("\nBytes UART:\n")

for d in decoded:

    bits_str = "".join(str(b) for b in d["bits"])

    print(
        f"{d['hex']} "
        f"'{d['char']}' "
        f"bits={bits_str} "
        f"t={d['time']:.3f} us"
    )

msg = "".join(
    chr(d["byte"]) if 32 <= d["byte"] <= 126 else "."
    for d in decoded
)

print("\nMensagem ASCII:")
print(msg)

# ==========================================
# VISUALIZAÇÃO
# ==========================================

view = df[
    (df["time_us"] >= inicio_us) &
    (df["time_us"] <= fim_us)
].copy()

if view.empty:
    raise RuntimeError("Janela do gráfico vazia.")

plt.figure(figsize=(18, 6))

# waveform TX
plt.step(
    view["time_us"],
    view["TX"],
    where="post",
    linewidth=2
)

# linhas de transição
for t in transitions:

    x = t["time_us"]

    if inicio_us <= x <= fim_us:

        plt.axvline(
            x,
            linestyle="--",
            linewidth=0.8,
            alpha=0.5
        )

# grade temporal UART
t = 0

while t <= fim_us:

    plt.axvline(
        t,
        linewidth=0.4,
        alpha=0.2
    )

    t += BIT_TIME_US

# ==========================================
# DESENHAR BYTES UART
# ==========================================

BUS_Y = 1.35

for d in decoded:

    x0 = d["time"]
    x1 = x0 + 10 * BIT_TIME_US

    center = (x0 + x1) / 2

    if inicio_us <= center <= fim_us:

        # linha do frame
        plt.hlines(
            BUS_Y,
            x0,
            x1,
            linewidth=2
        )

        # texto HEX + ASCII
        plt.text(
            center,
            BUS_Y + 0.08,
            f"{d['hex']} '{d['char']}'",
            ha="center",
            va="bottom",
            fontsize=10
        )

        # marcador do início
        plt.axvline(
            x0,
            linestyle="--",
            linewidth=0.8,
            alpha=0.5
        )

# ==========================================
# AJUSTES FINAIS
# ==========================================

plt.yticks([0, 1], ["0", "1"])

plt.xlabel("Tempo (us)")
plt.ylabel("TX")

plt.title(
    f"UART TX Waveform + Decodificação UART ({BAUD} baud)"
)

plt.xlim(inicio_us, fim_us)
plt.ylim(-0.5, 2.0)

plt.grid(alpha=0.2)

plt.tight_layout()
plt.show()
