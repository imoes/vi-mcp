% Z17 English grammar (stage 1 prototype). Same input and output contract as de.lp.

% ---------------------------------------------------------------------------------------------------------------- noun phrases
first_vowel(N) :- np_adj(N,A), en_vowel(A).
first_vowel(N) :- not np_adj(N,_), np_noun(N,P), en_vowel(P).
npw(N,1,0,"the",np(N)) :- np_det(N,def).
npw(N,1,0,"a",np(N)) :- np_det(N,indef), np_num(N,sg), not first_vowel(N).
npw(N,1,0,"an",np(N)) :- np_det(N,indef), np_num(N,sg), first_vowel(N).
npw(N,1,0,"no",np(N)) :- np_det(N,neg).
npw(N,2,0,S,adj(N)) :- np_adj(N,A), en_adj(A,S).
npw(N,3,0,S,np(N)) :- np_noun(N,P), np_num(N,sg), en_noun(P,S,_).
npw(N,3,0,S,np(N)) :- np_noun(N,P), np_num(N,pl), en_noun(P,_,S).
npw(N,4+2*I,0,Nm,name(N,I)) :- np_name(N,I,Nm).
npw(N,3+2*I,0,"and",name(N,I)) :- np_name(N,I,_), I > 0, I = #max{ J : np_name(N,J,_) }.

% ---------------------------------------------------------------------------------------------------------------- clauses
% slots (K2): 0 complementiser, 1 subject, 2 do-auxiliary, 3 not (do-support), 4 verb, 5 not (after the copula), 6 preposition,
% 7 object or predicative
is_verb(C) :- cpred(C,P), en_verb(P,_,_,_).
is_cop(C) :- cpred(C,P), not is_verb(C).
plural(C) :- subj(C,N), np_num(N,pl).
slot(N,C,1) :- subj(C,N).
slot(N,C,7) :- obj(C,N).
compword(reason,"because"). compword(that,"that").
cw(C,0,0,0,S,comp(C)) :- comp(C,K), compword(K,S).
cw(C,4,0,0,S,pred(C)) :- is_verb(C), pol(C,pos), not plural(C), cpred(C,P), en_verb(P,_,S,_).
cw(C,4,0,0,S,pred(C)) :- is_verb(C), pol(C,pos), plural(C), cpred(C,P), en_verb(P,S,_,_).
cw(C,2,0,0,"does",neg(C)) :- is_verb(C), pol(C,cneg), not plural(C).
cw(C,2,0,0,"do",neg(C)) :- is_verb(C), pol(C,cneg), plural(C).
cw(C,3,0,0,"not",neg(C)) :- is_verb(C), pol(C,cneg).
cw(C,4,0,0,S,pred(C)) :- is_verb(C), pol(C,cneg), cpred(C,P), en_verb(P,S,_,_).
conj(N,I) :- obj_conj(N,I).
conj(N,0) :- obj(_,N), not obj_conj(N,_).
conj(N,0) :- subj(_,N).
last_conj(C,M) :- obj(C,_), M = #max{ I : obj(C,N), conj(N,I) }.
cw(C,7,20*I,0,"and",conj(N)) :- obj(C,N), conj(N,I), I > 0, last_conj(C,I).
cw(C,7,20*I+1,0,Pr,pred(C)) :- is_verb(C), cpred(C,P), en_verb(P,_,_,Pr), Pr != "", obj(C,N), conj(N,I).
cw(C,4,0,0,"is",pred(C)) :- is_cop(C), not plural(C).
cw(C,4,0,0,"are",pred(C)) :- is_cop(C), plural(C).
cw(C,5,0,0,"not",neg(C)) :- is_cop(C), pol(C,cneg).
cw(C,7,0,0,S,pred(C)) :- is_cop(C), cpred(C,A), en_adj(A,S).
pnoun(C,P) :- is_cop(C), cpred(C,P), en_noun(P,_,_).
cw(C,7,1,0,"a",pred(C)) :- pnoun(C,P), not en_vowel(P).
cw(C,7,1,0,"an",pred(C)) :- pnoun(C,P), en_vowel(P).
cw(C,7,2,0,S,pred(C)) :- pnoun(C,P), en_noun(P,S,_).
cw(C,K,20*I+2+K3,P,S,Src) :- slot(N,C,K), conj(N,I), npw(N,K3,P,S,Src).

% ---------------------------------------------------------------------------------------------------------------- top level
w(1,K2*100+K3,0,P,S,Src) :- cw(C,K2,K3,P,S,Src), top(C).
w(0,1,0,0,"it",nd(C)) :- nd(C). w(0,2,0,0,"cannot",nd(C)) :- nd(C). w(0,3,0,0,"be",nd(C)) :- nd(C).
w(0,4,0,0,"derived",nd(C)) :- nd(C).
w(1,K3,0,P,S,Src) :- npw(N,K3,P,S,Src), top_np(N).
