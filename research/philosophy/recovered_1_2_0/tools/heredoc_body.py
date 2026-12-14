"""Print the body of the FIRST `python3 - <<'EOF'` heredoc of a command file (nothing else of the command)."""
import sys, re
s = open(sys.argv[1], encoding="utf-8").read()
m = re.search(r"python3 - <<'?EOF'?\n(.*?)\nEOF(?:\n|$)", s, re.S)
sys.stdout.write(m.group(1) + "\n")
