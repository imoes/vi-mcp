% Z13 rules (PREREG_Z13 §4.4): two-host questions over the candidates' inventory facts. Stratified; the answer rules are positive and
% carry their supporting objects (why/3). Negation appears only in the named states, never in a justification (xclingo principle).
%
% Input facts (vocabulary; anything else is refused before solving):
%   page(O,H)         candidate object O is the inventory page of host H
%   short(H,S)        S is the first label of H
%   attr(H,K,V,O)     K in "os","gateway","type","pve_role","pve_host","it_site"; O = the page stating it
%   ip(H,V,O)         an IPv4 address of H stated on O
%   guest(N,G,O)      node N's guest table (on O) lists the guest named G
%   goal(R,M,S)       R relation, M = host_of | self, S the entity's short name; or goal_none.

node(N) :- attr(N,"pve_role","host",_).

% --- where the entity runs: two sources (the guest's own page, the node's guest table) ---
on(S,N,O) :- goal(_,host_of,S), short(V,S), attr(V,"pve_host",NS,O), short(N,NS), node(N).
on(S,N,O) :- goal(_,host_of,S), guest(N,S,O), node(N).
host(S,N) :- on(S,N,_).
contradiction_host :- host(S,N1), host(S,N2), N1 != N2.

% --- the host whose property is asked ---
target(N,O) :- goal(_,host_of,S), on(S,N,O), not contradiction_host.
target(H,none) :- goal(_,self,S), short(H,S).
tgt(H) :- target(H,_).

value(V,H,O) :- goal(R,_,_), R != "ip", tgt(H), attr(H,R,V,O).
value(V,H,O) :- goal("ip",_,_), tgt(H), ip(H,V,O).
functional("os"). functional("gateway"). functional("type"). functional("pve_role"). functional("pve_host"). functional("it_site").
contradiction_value :- goal(R,_,_), functional(R), value(V1,_,_), value(V2,_,_), V1 != V2.
has_value :- value(_,_,_).

% --- justification: the link (object, or none for a one-hop goal) and the object stating the value ---
why(V,OL,OV) :- value(V,H,OV), target(H,OL).
answer(V) :- value(V,_,_), not st(contradiction).

% --- type errors (the only reason for a repair round) ---
type_error(host_of_a_node) :- goal(_,host_of,S), short(H,S), node(H), not host(S,_).
#defined known/1.
% a name the store knows (known/1, the gazetteer) but no candidate holds is candidate-relative: unknown, not an error
type_error(entity_without_facts) :- goal(_,_,S), not short(_,S), not guest(_,S,_), not known(S).

% --- named states: exactly one ---
st(no_goal) :- goal_none.
st(contradiction) :- contradiction_host.
st(contradiction) :- contradiction_value.
st(unknown_host) :- goal(_,host_of,S), not host(S,_), not st(no_goal).
st(unknown_entity) :- goal(_,self,S), not short(_,S).
st(unknown_attr) :- tgt(_), not has_value, not st(contradiction).
st(answered) :- has_value, not st(contradiction).
missing(host_of(S)) :- st(unknown_host), goal(_,host_of,S).
missing(attr(H,R)) :- st(unknown_attr), tgt(H), goal(R,_,_).

#show st/1. #show answer/1. #show why/3. #show missing/1. #show type_error/1. #show host/2.
