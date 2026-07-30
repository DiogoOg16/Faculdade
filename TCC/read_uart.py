75% de armazenamento usado … 
Se você atingir o limite, não poderá criar, editar ou fazer upload de arquivos. Aproveite 30 GB de armazenamento pagando R$ 0 por 1 mês R$ 4,50.

from pathlib import Path
import re
import pandas as pd
import matplotlib.pyplot as plt


src = Path("nteste.txt")   
BAUD_RATE = 115_200
BIT_TIME_US = 1_000_000 / BAUD_RATE  # em us

text = src.read_text(errors="ignore")

def time_to_us(value, unit):
    value = float(value)

    unit = unit.lower()

    if unit == "s":
        return value * 1_000_000
    elif unit == "ms":
        return value * 1_000
    elif unit == "us":
        return value
    elif unit == "ns":
        return value / 1_000
    else:
        raise ValueError(f"Unidade de tempo desconhecida: {unit}")

rows = []

for line in text.splitlines():
    m = re.match(
        r"\s*(\d+)\s+([0-9A-Fa-f]+)\s+([0-9.]+)\s+([mun]?s)\s*$",
        line
    )

    if m:
        sample, tx, t_value, t_unit = m.groups()

        rows.append({
            "sample": int(sample),
            "TX": int(tx, 16),
            "time_us": time_to_us(t_value, t_unit)
        })

df = pd.DataFrame(rows)

if df.empty:
    raise RuntimeError("Nenhuma linha válida foi encontrada no arquivo.")

print(df.head())
print(f"Total de amostras: {len(df)}")
print(f"Tempo inicial: {df['time_us'].iloc[0]:.6f} us")
print(f"Tempo final:   {df['time_us'].iloc[-1]:.6f} us")
print(f"Bit time UART: {BIT_TIME_US:.6f} us")

def sample_tx_at(time_us):
    idx = (df["time_us"] - time_us).abs().idxmin()
    row = df.loc[idx]
    return int(row["TX"]), int(row["sample"]), float(row["time_us"])

decoded = []

tx = df["TX"].to_numpy()
times = df["time_us"].to_numpy()

i = 1

while i < len(df):

    if tx[i - 1] == 1 and tx[i] == 0:
        start_time = times[i]

        bits = []
        bit_samples = []

        for b in range(8):
            t_sample = start_time + (1.5 + b) * BIT_TIME_US
            bit, sample_idx, real_time = sample_tx_at(t_sample)

            bits.append(bit)
            bit_samples.append({
                "bit_index": b,
                "bit": bit,
                "target_time_us": t_sample,
                "sample": sample_idx,
                "real_time_us": real_time
            })


        stop_target = start_time + 9.5 * BIT_TIME_US
        stop_bit, stop_sample, stop_real_time = sample_tx_at(stop_target)

        byte_val = 0
        for b, bit in enumerate(bits):
            byte_val |= (bit << b)

        char = chr(byte_val) if 32 <= byte_val <= 126 else "."

        decoded.append({
            "frame": len(decoded),
            "start_time_us": start_time,
            "start_sample": int(df.iloc[i]["sample"]),
            "bits_lsb_first": bits,
            "byte": byte_val,
            "hex": f"0x{byte_val:02X}",
            "char": char,
            "stop_bit": stop_bit,
            "stop_sample": stop_sample,
            "stop_time_us": stop_real_time,
            "bit_samples": bit_samples
        })

        next_time = start_time + 10 * BIT_TIME_US
        while i < len(df) and times[i] < next_time:
            i += 1

    else:
        i += 1

print("\nBytes decodificados:")

for d in decoded:
    bits_str = "".join(str(b) for b in d["bits_lsb_first"])
    print(
        f"frame {d['frame']:02d}: "
        f"t={d['start_time_us']:.3f} us | "
        f"bits LSB={bits_str} | "
        f"{d['hex']} | char='{d['char']}' | "
        f"stop={d['stop_bit']}"
    )

msg = "".join(chr(d["byte"]) for d in decoded)
print("\nMensagem parcial/completa:")
print(repr(msg))

inicio_us = 0
fim_us = 270

view = df[(df["time_us"] >= inicio_us) & (df["time_us"] <= fim_us)].copy()

plt.figure(figsize=(18, 6))

# TX
plt.step(view["time_us"], view["TX"] + 2, where="post", linewidth=1.5)
plt.hlines(2, view["time_us"].min(), view["time_us"].max(), linewidth=0.7)
plt.text(view["time_us"].min() - 3, 2.5, "TX", va="center", ha="right", fontsize=11)

t = 0
while t <= fim_us:
    plt.axvline(t, linewidth=0.4, alpha=0.25)
    t += BIT_TIME_US

BUS_Y = 4

for d in decoded:
    x0 = d["start_time_us"]
    x1 = d["start_time_us"] + 10 * BIT_TIME_US
    center = (x0 + x1) / 2

    if view["time_us"].min() <= center <= view["time_us"].max():
        plt.hlines(BUS_Y, x0, x1, linewidth=2.2)
        plt.text(
            center,
            BUS_Y + 0.15,
            f"{d['hex']} '{d['char']}'",
            ha="center",
            va="bottom",
            fontsize=11
        )

plt.text(view["time_us"].min() - 3, BUS_Y, "BUS", va="center", ha="right", fontsize=11)

plt.yticks([])
plt.xlabel("Tempo (us)")
plt.title("UART TX — waveform com BUS decodificado em HEX/ASCII")
plt.xlim(inicio_us, fim_us)
plt.ylim(0, 5.5)
plt.tight_layout()
plt.show()


