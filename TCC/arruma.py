from pathlib import Path
import re

# ==========================================
# ARQUIVO ORIGINAL
# ==========================================

src = Path("uart0soc")

# ==========================================
# ARQUIVO LIMPO
# ==========================================

dst = Path("uart0soc_clean.txt")

# ==========================================
# LEITURA
# ==========================================

text = src.read_text(errors="ignore")

clean_lines = []

for line in text.splitlines():

    m = re.match(
        r"\s*(-?\d+)\s+([0-9A-Fa-f]+)\s+(-?[0-9.]+)\s+([mun]?s)",
        line
    )

    if not m:
        continue

    sample, tx, time_val, unit = m.groups()

    time_val = float(time_val)

    # converter para us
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

    # manter somente tempos >= 0
    if time_us >= 0:
        clean_lines.append(line)

# ==========================================
# SALVAR
# ==========================================

dst.write_text("\n".join(clean_lines))

print("Arquivo limpo salvo como:")
print(dst)

print()
print("Total de linhas válidas:")
print(len(clean_lines))
