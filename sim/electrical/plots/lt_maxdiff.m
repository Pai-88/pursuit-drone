function [d, n] = lt_maxdiff(P, circuit, unit)
%LT_MAXDIFF  Largest |LTspice - ngspice| among the compared numbers of one circuit and unit (compare.csv).
C = lt_read(P, 'compare');
k = C.circuit == circuit & C.unit == unit;
d = max(abs(C.difference(k)));
n = nnz(k);
end
