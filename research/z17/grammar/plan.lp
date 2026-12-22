% Z17 sentence plan (stage 2, rule-only; language-independent). Input: an item as facts (z17_grammar.py item_facts):
%   atom(Id,P,Arity). arg(Id,1,E). arg(Id,2,E). cneg(Id) (classically negated). holds_t(Id). derived(Id). shown(Id). level(Id,L).
%   because_t(H,B). because_not_t(H,N). plan(holds(Id)). plan(because(H,B)). plan(because_not(H,N)).
% Output for the language files: clauses and NPs in the vocabulary of de.lp / en.lp, their placement place(C,K1), and the map
% srcmap(GrammarSource, PlanAtom) from the grammar's token sources to target atoms.

is_class(P) :- noun(P,_,_,_,_,_,_).
class_atom(E,K) :- holds_t(K), atom(K,P,1), is_class(P), arg(K,1,E), not cneg(K).

% ------------------------------------------------------------------------------------------------------------ sentences
% one sentence per derived atom; shown atoms first, then by level (higher first), then by id
before(H1,H2) :- derived(H1), derived(H2), shown(H1), not shown(H2).
before(H1,H2) :- derived(H1), derived(H2), shown(H1), shown(H2), H1 < H2.
before(H1,H2) :- derived(H1), derived(H2), not shown(H1), not shown(H2), level(H1,L1), level(H2,L2), L1 > L2.
before(H1,H2) :- derived(H1), derived(H2), not shown(H1), not shown(H2), level(H1,L), level(H2,L), H1 < H2.
sent(H,S) :- derived(H), S = #count{ H2 : before(H2,H) }.

% ------------------------------------------------------------------------------------------------------------ reasons
% aggregation (positive reasons of one sentence): same property, same polarity, subjects of one class -> one clause with a plural
% subject; same relation, same subject, same polarity -> one clause with coordinated objects. Class atoms are never aggregated.
subj_class(B,P) :- arg(B,1,E), class_atom(E,K), atom(K,P,1).
agg_key(H,B,k1(P,Pol,C)) :- because_t(H,B), atom(B,P,1), not is_class(P), polar(B,Pol), subj_class(B,C).
agg_key(H,B,k3(P,X,Pol)) :- because_t(H,B), atom(B,P,2), arg(B,1,X), polar(B,Pol).
agg_key(H,B,k0(B)) :- because_t(H,B), atom(B,P,1), is_class(P).
polar(B,neg) :- cneg(B).
polar(B,pos) :- atom(B,_,_), not cneg(B).
grp(H,B,R) :- agg_key(H,B,Key), R = #min{ B2 : agg_key(H,B2,Key) }.
rep(H,R) :- grp(H,_,R).
% reason segments: positive groups by representative id, then the default-negated literal (at most one per support)
pos_before(H,R,C) :- rep(H,R), C = #count{ R2 : rep(H,R2), R2 < R }.
pos_index(H,R,C+1) :- pos_before(H,R,C).
npos(H,N) :- derived(H), N = #count{ R : rep(H,R) }.
nd_index(H,N,I) :- because_not_t(H,N), npos(H,P), I = P + 1.
nnd(H,K) :- derived(H), K = #count{ N : because_not_t(H,N) }.
nseg(H,P+K) :- npos(H,P), nnd(H,K).

% ------------------------------------------------------------------------------------------------------------ clauses and NPs
% main clause of sentence H
clause(cl(H,0)) :- derived(H).
cpred(cl(H,0),P) :- derived(H), atom(H,P,_). order(cl(H,0),main) :- derived(H).
clause_src(cl(H,0),holds(H)) :- derived(H).
place(cl(H,0),S*1000) :- sent(H,S).
% a positive reason group
clause(cl(H,R)) :- rep(H,R).
cpred(cl(H,R),P) :- rep(H,R), atom(R,P,_). order(cl(H,R),sub) :- rep(H,R).
clause_src(cl(H,R),holds(B)) :- grp(H,B,R).
place(cl(H,R),S*1000+10*I+5) :- rep(H,R), sent(H,S), pos_index(H,R,I).
% the default-negated literal: its clause is embedded under "not derivable" (dass/that)
clause(cl(H,nd(N))) :- because_not_t(H,N).
cpred(cl(H,nd(N)),P) :- because_not_t(H,N), atom(N,P,_).
order(cl(H,nd(N)),sub) :- because_not_t(H,N).
clause_src(cl(H,nd(N)),because_not(H,N)) :- because_not_t(H,N).
place(cl(H,nd(N)),S*1000+10*I+7) :- because_not_t(H,N), sent(H,S), nd_index(H,N,I).
% members (atoms) a clause stands for
member(cl(H,0),H) :- derived(H).
member(cl(H,R),B) :- grp(H,B,R).
member(cl(H,nd(N)),N) :- because_not_t(H,N).
pol(C,cneg) :- clause(C), member(C,B), cneg(B).
pol(C,pos) :- clause(C), not pol(C,cneg).

% subject NP: the members' subjects (bare names when the predicate is a class noun); object NP: the common object
bare(C) :- cpred(C,P), is_class(P).
% passive(C): set by a language file; the object is then the surface subject and the agent a PP (plan_de.lp)
subj(C,n(C,s)) :- clause(C), not passive(C).
np(n(C,s)) :- clause(C).
subj_ent(C,E) :- member(C,B), arg(B,1,E).
name_rank(C,E,I) :- subj_ent(C,E), I = #count{ E2 : subj_ent(C,E2), E2 < E }.
np_name(n(C,s),I,E) :- name_rank(C,E,I).
np_num(n(C,s),pl) :- clause(C), #count{ E : subj_ent(C,E) } > 1.
np_num(n(C,s),sg) :- clause(C), not np_num(n(C,s),pl).
np_det(n(C,s),def) :- clause(C), not bare(C).
np_det(n(C,s),none) :- bare(C).
np_noun(n(C,s),P) :- clause(C), not bare(C), subj_ent(C,E), class_atom(E,K), atom(K,P,1).
obj_ent(C,O) :- member(C,B), arg(B,2,O).
obj_rank(C,O,I) :- obj_ent(C,O), I = #count{ O2 : obj_ent(C,O2), O2 < O }.
obj(C,n(C,o,O)) :- obj_ent(C,O), not passive(C).
obj_conj(n(C,o,O),I) :- obj_rank(C,O,I).
np(n(C,o,O)) :- obj_ent(C,O).
np_name(n(C,o,O),0,O) :- obj_ent(C,O).
np_num(n(C,o,O),sg) :- obj_ent(C,O).
np_det(n(C,o,O),def) :- obj_ent(C,O).
np_noun(n(C,o,O),P) :- obj_ent(C,O), class_atom(O,K), atom(K,P,1).

% sources: grammar token sources -> target atoms
srcmap(pred(C),X) :- clause_src(C,X).
srcmap(neg(C),X) :- clause_src(C,X).
srcmap(np(n(C,s)),holds(K)) :- subj_ent(C,E), class_atom(E,K), not bare(C).
srcmap(np(n(C,o,O)),holds(K)) :- obj_ent(C,O), class_atom(O,K).
srcmap(name(n(C,s),I),X) :- name_rank(C,E,I), member(C,B), arg(B,1,E), src_of(C,B,X).
srcmap(name(n(C,o,O),0),X) :- obj_ent(C,O), member(C,B), arg(B,2,O), src_of(C,B,X).
srcmap(conj(n(C,o,O)),X) :- obj_ent(C,O), member(C,B), arg(B,2,O), src_of(C,B,X).
src_of(C,B,holds(B)) :- member(C,B), clause_src(C,holds(_)).
src_of(C,B,because_not(H,B)) :- member(C,B), clause_src(C,because_not(H,B)).

% grammar tokens placed into the text: t(K1, K2, Part, String, Source)
t(K1,K2*100+K3,Pt,S,X) :- place(C,K1), cw(C,K2,K3,Pt,S,Src), srcmap(Src,X).
unmapped(C,Src) :- place(C,_), cw(C,_,_,_,_,Src), not srcmap(Src,_).

% punctuation and capitals come from the language files: seg_last(K1,K2) = the last word of a segment
seg_last(K1,K2) :- t(K1,_,_,_,_), K2 = #max{ X : t(K1,X,_,_,_) }.
sent_of(K1,S) :- t(K1,_,_,_,_), S = K1 / 1000.
sent_last(S,K1) :- sent_of(_,S), K1 = #max{ X : sent_of(X,S) }.
sent_first(S,K1) :- sent_of(_,S), K1 = #min{ X : sent_of(X,S) }.
