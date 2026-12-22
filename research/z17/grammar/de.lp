% Z17 German grammar (stage 1 prototype). Written after the minimal-pair suites (41c2a6e9, 2413082a); no model.
% Input: lexicon facts (z17_grammar.py lexicon_facts), a plan (np/clause/nd specs as facts), lang(de).
% Output: w(K1,K2,K3,Part,String,Source) — one morpheme; a word = the parts of one (K1,K2,K3), in Part order; words in key order.
% Every token carries the plan atom it realises (Source); common.lp holds the provenance constraints.

% ---------------------------------------------------------------------------------------------------------------- closed classes
art(def,m,sg,nom,"der"). art(def,m,sg,acc,"den"). art(def,m,sg,dat,"dem"). art(def,m,sg,gen,"des").
art(def,f,sg,nom,"die"). art(def,f,sg,acc,"die"). art(def,f,sg,dat,"der"). art(def,f,sg,gen,"der").
art(def,n,sg,nom,"das"). art(def,n,sg,acc,"das"). art(def,n,sg,dat,"dem"). art(def,n,sg,gen,"des").
art(def,G,pl,nom,"die") :- gender(G). art(def,G,pl,acc,"die") :- gender(G).
art(def,G,pl,dat,"den") :- gender(G). art(def,G,pl,gen,"der") :- gender(G).
art(indef,m,sg,nom,"ein"). art(indef,m,sg,acc,"einen"). art(indef,m,sg,dat,"einem"). art(indef,m,sg,gen,"eines").
art(indef,f,sg,nom,"eine"). art(indef,f,sg,acc,"eine"). art(indef,f,sg,dat,"einer"). art(indef,f,sg,gen,"einer").
art(indef,n,sg,nom,"ein"). art(indef,n,sg,acc,"ein"). art(indef,n,sg,dat,"einem"). art(indef,n,sg,gen,"eines").
art(neg,m,sg,nom,"kein"). art(neg,m,sg,acc,"keinen"). art(neg,m,sg,dat,"keinem"). art(neg,m,sg,gen,"keines").
art(neg,f,sg,nom,"keine"). art(neg,f,sg,acc,"keine"). art(neg,f,sg,dat,"keiner"). art(neg,f,sg,gen,"keiner").
art(neg,n,sg,nom,"kein"). art(neg,n,sg,acc,"kein"). art(neg,n,sg,dat,"keinem"). art(neg,n,sg,gen,"keines").
art(neg,G,pl,nom,"keine") :- gender(G). art(neg,G,pl,acc,"keine") :- gender(G).
art(neg,G,pl,dat,"keinen") :- gender(G). art(neg,G,pl,gen,"keiner") :- gender(G).
gender(m;f;n).

% adjective declension type chosen by the determiner (Leiß draft pp. 99–109: definite → weak, ein/kein → mixed, none → strong;
% kein in the plural → weak)
adjf(def,sg,weak). adjf(def,pl,weak). adjf(indef,sg,mixed). adjf(neg,sg,mixed). adjf(neg,pl,weak).
adjf(none,sg,strong). adjf(none,pl,strong). adjf(indef,pl,strong).
% endings (Duden; Leiß p. 57 Table 1)
end(weak,G,sg,nom,"e") :- gender(G). end(weak,m,sg,acc,"en"). end(weak,f,sg,acc,"e"). end(weak,n,sg,acc,"e").
end(weak,G,sg,dat,"en") :- gender(G). end(weak,G,sg,gen,"en") :- gender(G). end(weak,G,pl,C,"en") :- gender(G), case(C).
end(mixed,m,sg,nom,"er"). end(mixed,f,sg,nom,"e"). end(mixed,n,sg,nom,"es").
end(mixed,m,sg,acc,"en"). end(mixed,f,sg,acc,"e"). end(mixed,n,sg,acc,"es").
end(mixed,G,sg,dat,"en") :- gender(G). end(mixed,G,sg,gen,"en") :- gender(G).
end(strong,m,sg,nom,"er"). end(strong,m,sg,acc,"en"). end(strong,m,sg,dat,"em"). end(strong,m,sg,gen,"en").
end(strong,f,sg,nom,"e"). end(strong,f,sg,acc,"e"). end(strong,f,sg,dat,"er"). end(strong,f,sg,gen,"er").
end(strong,n,sg,nom,"es"). end(strong,n,sg,acc,"es"). end(strong,n,sg,dat,"em"). end(strong,n,sg,gen,"en").
end(strong,G,pl,nom,"e") :- gender(G). end(strong,G,pl,acc,"e") :- gender(G).
end(strong,G,pl,dat,"en") :- gender(G). end(strong,G,pl,gen,"er") :- gender(G).
case(nom;acc;dat;gen).
% preposition + definite article contraction, singular masculine/neuter dative (Leiß p. 81: contracting prepositions)
contract("von","vom"). contract("in","im"). contract("bei","beim"). contract("zu","zum"). contract("an","am").

% ---------------------------------------------------------------------------------------------------------------- noun phrases
% np(N): np_noun(N,P) | no noun (bare names); np_det(N,D); np_adj(N,A); np_num(N,Num); np_name(N,I,Name); case(N,C) from context.
gen_of(N,G) :- np_noun(N,P), noun(P,_,G,_,_,_,_).
nform(N,S) :- np_noun(N,P), np_num(N,sg), ncase(N,nom), noun(P,S,_,_,_,_,_).
nform(N,S) :- np_noun(N,P), np_num(N,sg), ncase(N,C), C != nom, C != gen, noun(P,S,_,D,_,_,_), D != weak.
nform(N,S) :- np_noun(N,P), np_num(N,sg), ncase(N,C), C != nom, C != gen, noun(P,_,_,weak,S,_,_).
nform(N,S) :- np_noun(N,P), np_num(N,sg), ncase(N,gen), noun(P,_,_,_,S,_,_).
nform(N,S) :- np_noun(N,P), np_num(N,pl), ncase(N,C), C != dat, noun(P,_,_,_,_,S,_).
nform(N,S) :- np_noun(N,P), np_num(N,pl), ncase(N,dat), noun(P,_,_,_,_,_,S).

contracted(N) :- in_pp(N,Prep), np_det(N,def), np_num(N,sg), ncase(N,dat), gen_of(N,G), G != f, contract(Prep,_).

% tokens inside an NP: npw(N, K3, Part, String, Source)
npw(N,1,0,S,np(N)) :- np_det(N,D), D != none, gen_of(N,G), np_num(N,Num), ncase(N,C), art(D,G,Num,C,S), not contracted(N).
npw(N,2,0,S,adj(N)) :- np_adj(N,A), adj(A,_,S).
npw(N,2,1,E,adj(N)) :- np_adj(N,A), np_det(N,D), np_num(N,Num), adjf(D,Num,T), gen_of(N,G), ncase(N,C), end(T,G,Num,C,E).
npw(N,3,0,S,np(N)) :- nform(N,S).
npw(N,4+2*I,0,Nm,name(N,I)) :- np_name(N,I,Nm).
npw(N,3+2*I,0,"und",name(N,I)) :- np_name(N,I,_), I > 0, I = #max{ J : np_name(N,J,_) }.
% a bare-name NP (no noun) has no np(N) plan atom: it consists of its names only

% ---------------------------------------------------------------------------------------------------------------- clauses
% clause(C): cpred(C,P); subj(C,N); obj(C,N); order(C,main|sub); pol(C,pos|cneg); comp(C,reason|that) when embedded.
ncase(N,nom) :- subj(_,N).
ncase(N,C) :- obj(Cl,N), cpred(Cl,P), verb(P,_,_,_,_,_,_,C).
ncase(N,C) :- np_case(N,C).
in_pp(N,Prep) :- obj(Cl,N), cpred(Cl,P), verb(P,_,_,_,_,_,Prep,_), Prep != "".

is_verb(C) :- cpred(C,P), verb(P,_,_,_,_,_,_,_), not passive(C).
is_cop(C) :- cpred(C,P), not is_verb(C), not passive(C).
plural(C) :- subj(C,N), np_num(N,pl).

% slots in the clause (K2): 0 complementiser, 1 subject, 2 finite (main), 3 light object, 4 nicht, 5 PP, 6 predicative,
% 7 separated prefix (main), 8 finite (sub, prefix glued)
fin_slot(C,2) :- order(C,main).
fin_slot(C,8) :- order(C,sub).
slot(N,C,1) :- subj(C,N).
slot(N,C,3) :- obj(C,N), not in_pp(N,_).
slot(N,C,5) :- obj(C,N), in_pp(N,_).

cw(C,0,0,0,S,comp(C)) :- comp(C,K), compword(K,S).
compword(reason,"weil"). compword(that,"dass").
% finite verb
cw(C,2,0,0,S,pred(C)) :- is_verb(C), order(C,main), cpred(C,P), not plural(C), verb(P,_,_,_,S,_,_,_).
cw(C,2,0,0,S,pred(C)) :- is_verb(C), order(C,main), cpred(C,P), plural(C), verb(P,_,_,_,_,S,_,_).
cw(C,8,0,0,Pre,pred(C)) :- is_verb(C), order(C,sub), cpred(C,P), verb(P,_,_,Pre,_,_,_,_), Pre != "".
cw(C,8,0,1,S,pred(C)) :- is_verb(C), order(C,sub), cpred(C,P), not plural(C), verb(P,_,_,_,S,_,_,_).
cw(C,8,0,1,S,pred(C)) :- is_verb(C), order(C,sub), cpred(C,P), plural(C), verb(P,_,_,_,_,S,_,_).
cw(C,7,0,0,Pre,pred(C)) :- is_verb(C), order(C,main), cpred(C,P), verb(P,_,_,Pre,_,_,_,_), Pre != "".
% copula
cw(C,K,0,0,"ist",pred(C)) :- is_cop(C), fin_slot(C,K), not plural(C).
cw(C,K,0,0,"sind",pred(C)) :- is_cop(C), fin_slot(C,K), plural(C).
cw(C,6,0,0,S,pred(C)) :- is_cop(C), cpred(C,A), adj(A,S,_).
% predicative noun: ein/kein + nominative singular (the subject's number is singular in this fragment)
pnoun(C,P) :- is_cop(C), cpred(C,P), noun(P,_,_,_,_,_,_).
cw(C,6,1,0,S,pred(C)) :- pnoun(C,P), pol(C,pos), noun(P,_,G,_,_,_,_), art(indef,G,sg,nom,S).
cw(C,6,1,0,S,neg(C)) :- pnoun(C,P), pol(C,cneg), noun(P,_,G,_,_,_,_), art(neg,G,sg,nom,S).
cw(C,6,2,0,S,pred(C)) :- pnoun(C,P), noun(P,S,_,_,_,_,_).
% sentence negation nicht (not with a predicative noun, which takes kein)
cw(C,4,0,0,"nicht",neg(C)) :- pol(C,cneg), not pnoun(C,_).
% preposition (or its contraction with the article)
% coordinated objects: conjunct I of a clause's objects (default 0); "und" before the last, the preposition repeated per conjunct
conj(N,I) :- obj_conj(N,I).
conj(N,0) :- obj(_,N), not obj_conj(N,_).
conj(N,0) :- subj(_,N).
last_conj(C,M) :- obj(C,_), M = #max{ I : obj(C,N), conj(N,I) }.
cw(C,K,20*I,0,"und",conj(N)) :- obj(C,N), slot(N,C,K), conj(N,I), I > 0, last_conj(C,I).
cw(C,5,20*I+1,0,Prep,pred(C)) :- obj(C,N), conj(N,I), in_pp(N,Prep), not contracted(N).
cw(C,5,20*I+1,0,Ct,pred(C)) :- obj(C,N), conj(N,I), in_pp(N,Prep), contracted(N), contract(Prep,Ct).
% NP tokens into the clause
cw(C,K,20*I+2+K3,P,S,Src) :- slot(N,C,K), conj(N,I), npw(N,K3,P,S,Src).

% ---------------------------------------------------------------------------------------------------------------- top level
% a clause on its own (K1 = 1); an nd wrapper: "es ist nicht ableitbar," (K1 = 0) + the clause with "dass" (K1 = 1)
w(1,K2*100+K3,0,P,S,Src) :- cw(C,K2,K3,P,S,Src), top(C).
w(0,1,0,0,"es",nd(C)) :- nd(C). w(0,2,0,0,"ist",nd(C)) :- nd(C). w(0,3,0,0,"nicht",nd(C)) :- nd(C).
w(0,4,0,0,"ableitbar",nd(C)) :- nd(C). w(0,4,0,1,",",nd(C)) :- nd(C).
% an NP on its own
w(1,K3,0,P,S,Src) :- npw(N,K3,P,S,Src), top_np(N).
