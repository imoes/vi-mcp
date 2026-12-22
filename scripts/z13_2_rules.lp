% Z13-2 rules (PREREG_Z13_2 §4): five question types over the inventory facts of the pages at hand, with a fact-driven fetch.
% Stratified: default negation only on input facts (the pages present, what the fetcher reported), never on derived answers.
%
% Input (vocabulary of scripts/z13_2_kb.py): page/2, attr/4, ip/3, guest/5, unit/3, units_listed/2, container/4
% Fetcher reports: no_page(S) (no inventory page titled S), ambiguous(S) (more than one), searched(T) (pages mentioning T are
% present), truncated(T) (that search hit its page cap)
% Goal: goal(Type, A, B) with Type in count_guests, count_stopped, count_containers, absent_unit, with_image, agree, node_os;
%       or goal_none.

has_page(S) :- page(_,S).
settled(S) :- has_page(S).
settled(S) :- no_page(S).
settled(S) :- ambiguous(S).

% --- the anchor entity of a goal must have its page ---
anchor(N) :- goal(T,N,_), T != node_os, T != agree.
need(title(N)) :- anchor(N), not settled(N).
st(ambiguous_entity) :- anchor(N), ambiguous(N).
st(ambiguous_entity) :- goal(agree,G,_), ambiguous(G).
st(unknown_entity) :- anchor(N), no_page(N).

% --- counting ---
count(C) :- goal(count_guests,N,_), has_page(N), C = #count{ V : guest(N,V,_,_,_) }.
count(C) :- goal(count_stopped,N,_), has_page(N), C = #count{ V : guest(N,V,_,"stopped",_) }.
count(C) :- goal(count_containers,H,_), has_page(H), C = #count{ K : container(H,K,_,_) }.

% --- members of a node's guest table (absence and set) ---
member(G) :- goal(T,N,_), T = (absent_unit;with_image), guest(N,_,G,_,_).
need(title(G)) :- member(G), not settled(G).
inventoried(G) :- member(G), has_page(G).
not_inventoried(G) :- member(G), no_page(G).
not_inventoried(G) :- member(G), ambiguous(G).
decided(G) :- goal(absent_unit,_,_), inventoried(G), units_listed(G,_).
units_not_listed(G) :- goal(absent_unit,_,_), inventoried(G), not units_listed(G,_).
in_answer(G) :- goal(absent_unit,_,U), decided(G), not unit(G,U,_).
in_answer(G) :- goal(with_image,_,I), inventoried(G), container(G,_,I,_).

% --- consistency: the guest's own page vs every node table listing it ---
need(title(G)) :- goal(agree,G,_), not settled(G).
need(mention(G)) :- goal(agree,G,_), not searched(G).
says(page,N) :- goal(agree,G,_), attr(G,"pve_host",N,_).
says(table,N) :- goal(agree,G,_), guest(N,_,G,_,_).
named_node(N) :- says(_,N).
label(disagree) :- named_node(N1), named_node(N2), N1 != N2.
label(agree) :- says(page,N), says(table,N), not label(disagree).
label(one_source) :- named_node(_), not label(disagree), not label(agree).

% --- more than two hops: image -> hosts running it -> their node -> the node's OS ---
need(mention(I)) :- goal(node_os,I,_), not searched(I).
runs(H) :- goal(node_os,I,_), container(H,_,I,_).
need(mention(H)) :- runs(H), not searched(H).
node_of(H,N) :- runs(H), attr(H,"pve_host",N,_).
node_of(H,N) :- runs(H), guest(N,_,H,_,_).
has_node(H) :- node_of(H,_).
host_without_node(H) :- runs(H), searched(H), not has_node(H).
hop_node(N) :- node_of(_,N).
need(title(N)) :- hop_node(N), not settled(N).
os_of(V) :- hop_node(N), attr(N,"os",V,_).
node_without_os(N) :- hop_node(N), settled(N), not os_of_node(N).
os_of_node(N) :- hop_node(N), attr(N,"os",_,_).

% --- named states: exactly one ---
pending :- need(_).
st(no_goal) :- goal_none.
st(fetch) :- pending, not st(ambiguous_entity), not st(unknown_entity).
st(unknown_entity) :- goal(agree,G,_), settled(G), searched(G), not named_node(_), not ambiguous(G).
st(unknown_entity) :- goal(node_os,I,_), searched(I), not runs(_).
done :- not pending.
st(answered) :- done, count(_), not st(unknown_entity), not st(ambiguous_entity).
st(answered) :- done, goal(T,N,_), T = (absent_unit;with_image), has_page(N).
st(answered) :- done, label(_).
st(answered) :- done, goal(node_os,_,_), runs(_).

% --- answers, coverage and the truncation flag ---
answer_n(C) :- st(answered), count(C).
answer_set(G) :- st(answered), in_answer(G).
answer_label(L) :- st(answered), label(L).
answer_set(V) :- st(answered), goal(node_os,_,_), os_of(V).
cov(inventoried, C) :- st(answered), goal(with_image,_,_), C = #count{ G : inventoried(G) }.
cov(inventoried, C) :- st(answered), goal(absent_unit,_,_), C = #count{ G : decided(G) }.
cov(units_not_listed, C) :- st(answered), goal(absent_unit,_,_), C = #count{ G : units_not_listed(G) }.
cov(not_inventoried, C) :- st(answered), goal(T,_,_), T = (absent_unit;with_image), C = #count{ G : not_inventoried(G) }.
cov(hosts, C) :- st(answered), goal(node_os,_,_), C = #count{ H : runs(H) }.
cov(hosts_without_node, C) :- st(answered), goal(node_os,_,_), C = #count{ H : host_without_node(H) }.
cov(nodes, C) :- st(answered), goal(node_os,_,_), C = #count{ N : hop_node(N) }.
cov(nodes_without_os, C) :- st(answered), goal(node_os,_,_), C = #count{ N : node_without_os(N) }.
truncated_search(T) :- truncated(T).

% --- type errors (the only reason for a repair round) ---
type_error(count_of_a_non_node) :- goal(T,N,_), T = (count_guests;count_stopped;absent_unit;with_image), has_page(N),
                                   not attr(N,"pve_role","host",_), not guest(N,_,_,_,_).
#defined goal/3. #defined goal_none/0. #defined no_page/1. #defined ambiguous/1. #defined searched/1. #defined truncated/1.
#defined page/2. #defined attr/4. #defined guest/5. #defined unit/3. #defined units_listed/2. #defined container/4.

#show st/1. #show need/1. #show answer_n/1. #show answer_set/1. #show answer_label/1. #show cov/2. #show truncated_search/1.
#show type_error/1.
