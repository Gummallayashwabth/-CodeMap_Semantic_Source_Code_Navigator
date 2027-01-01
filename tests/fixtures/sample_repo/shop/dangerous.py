# If CodeMap ever executed this file, these lines would leave evidence / crash the run.
open("CODEMAP_EXECUTED_ME.txt", "w").write("executed")
raise SystemExit("CodeMap must never execute indexed code")


def harmless():
    return 1
