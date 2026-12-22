% Z17 German text layer over plan.lp: connectors, "es nicht ableitbar ist, dass", commas, full stop, capital letter.
conn_src(H,I,because(H,B)) :- pos_index(H,R,I), grp(H,B,R).
conn_src(H,I,because_not(H,N)) :- nd_index(H,N,I).
t(S*1000+10*I,0,0,"weil",X) :- sent(H,S), conn_src(H,I,X), I = 1.
t(S*1000+10*I,0,0,"und",X) :- sent(H,S), conn_src(H,I,X), I > 1, nseg(H,I).
% the not-derivable reason, verb-final because it stands under "weil": "es nicht ableitbar ist, dass <clause>"
t(S*1000+10*I+1,1,0,"es",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+1,2,0,"nicht",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+1,3,0,"ableitbar",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+1,4,0,"ist",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+1,4,8,",",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+6,0,0,"dass",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
% comma before "weil" (after the main clause) and between listed reasons ("A, B und C")
t(S*1000,K2,8,",",holds(H)) :- sent(H,S), seg_last(S*1000,K2).
t(K1,K2,8,",",holds(H)) :- sent(H,S), nseg(H,M), M >= 3, pos_index(H,R,I), I <= M - 2, K1 = S*1000+10*I+5, seg_last(K1,K2).
% full stop after the last word of the sentence
t(K1,K2,9,".",holds(H)) :- sent(H,S), sent_last(S,K1), seg_last(K1,K2).
% capital letter at the start of a sentence (closed-class words; names keep their spelling)
cap("der","Der"). cap("die","Die"). cap("das","Das"). cap("es","Es").
first_word(K1,K2) :- sent_first(_,K1), K2 = #min{ X : t(K1,X,_,_,_) }.
w(K1,K2,0,Pt,S,X) :- t(K1,K2,Pt,S,X), not first_word(K1,K2).
w(K1,K2,0,Pt,S,X) :- t(K1,K2,Pt,S,X), first_word(K1,K2), Pt > 0.
w(K1,K2,0,0,S2,X) :- t(K1,K2,0,S,X), first_word(K1,K2), cap(S,S2).
w(K1,K2,0,0,S,X) :- t(K1,K2,0,S,X), first_word(K1,K2), not cap(S,_).

% ------------------------------------------------------------------------------------------------------------ passive (Amendment 3)
% A main clause with an accusative object reads both ways when neither noun is masculine: nominative = accusative ("Die Datenbank delta
% liest die Abteilung eta"), and German allows the object first. Then, and only then, the clause is passive: the agent is marked by
% "von" + dative ("Die Abteilung eta wird von der Datenbank delta gelesen"). Needs the participle (part2); without it no passive.
no_case_mark(H,I) :- derived(H), arg(H,I,E), class_atom(E,K), atom(K,N,1), noun(N,_,G,_,_,_,_), G != m.
passive(cl(H,0)) :- derived(H), atom(H,P,2), verb(P,_,_,_,_,_,"",acc), part2(P,_), no_case_mark(H,1), no_case_mark(H,2).
subj(C,n(C,o,O)) :- passive(C), obj_ent(C,O).
agent(C,n(C,s)) :- passive(C).
ncase(N,dat) :- agent(_,N).
in_pp(N,"von") :- agent(_,N).
slot(N,C,5) :- agent(C,N).
conj(N,0) :- agent(_,N).
cw(C,2,0,0,"wird",pred(C)) :- passive(C).
cw(C,5,1,0,"von",pred(C)) :- agent(C,N), not contracted(N).
cw(C,5,1,0,"vom",pred(C)) :- agent(C,N), contracted(N).
cw(C,7,0,0,S,pred(C)) :- passive(C), cpred(C,P), part2(P,S).
