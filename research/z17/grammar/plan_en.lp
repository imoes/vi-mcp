% Z17 English text layer over plan.lp: connectors, "it cannot be derived that", commas, full stop, capital letter.
conn_src(H,I,because(H,B)) :- pos_index(H,R,I), grp(H,B,R).
conn_src(H,I,because_not(H,N)) :- nd_index(H,N,I).
t(S*1000+10*I,0,0,"because",X) :- sent(H,S), conn_src(H,I,X), I = 1.
t(S*1000+10*I,0,0,"and",X) :- sent(H,S), conn_src(H,I,X), I > 1, nseg(H,I).
t(S*1000+10*I+1,1,0,"it",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+1,2,0,"cannot",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+1,3,0,"be",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+1,4,0,"derived",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(S*1000+10*I+6,0,0,"that",X) :- sent(H,S), nd_index(H,N,I), X = because_not(H,N).
t(K1,K2,8,",",holds(H)) :- sent(H,S), nseg(H,M), M >= 3, pos_index(H,R,I), I <= M - 2, K1 = S*1000+10*I+5, seg_last(K1,K2).
t(K1,K2,9,".",holds(H)) :- sent(H,S), sent_last(S,K1), seg_last(K1,K2).
cap("the","The"). cap("it","It").
first_word(K1,K2) :- sent_first(_,K1), K2 = #min{ X : t(K1,X,_,_,_) }.
w(K1,K2,0,Pt,S,X) :- t(K1,K2,Pt,S,X), not first_word(K1,K2).
w(K1,K2,0,Pt,S,X) :- t(K1,K2,Pt,S,X), first_word(K1,K2), Pt > 0.
w(K1,K2,0,0,S2,X) :- t(K1,K2,0,S,X), first_word(K1,K2), cap(S,S2).
w(K1,K2,0,0,S,X) :- t(K1,K2,0,S,X), first_word(K1,K2), not cap(S,_).
