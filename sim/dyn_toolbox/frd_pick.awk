# Pull the displacement records of chosen nodes out of a CalculiX .frd result file.
# Usage: LC_ALL=C awk -v nodes=<file of node ids> -f frd_pick.awk result.frd > picked.txt
# Output, one line per node and mode: mode node ux uy uz
BEGIN {
    while ((getline line < nodes) > 0) want[line + 0] = 1
    mode = 0; indisp = 0
}
/^ -4  DISP/ { mode++; indisp = 1; next }
/^ -3/ { indisp = 0; next }
indisp && /^ -1/ {
    n = substr($0, 4, 10) + 0
    if (n in want) {
        printf "%d %d %s %s %s\n", mode, n, substr($0, 14, 12), substr($0, 26, 12), substr($0, 38, 12)
    }
}
