% Z17 provenance for whole items (PREREG_Z17 §4.2, H3): every token realises a target atom, every target atom is realised, and every
% grammar token of a placed clause is mapped to a target atom.
realised(X) :- w(_,_,_,_,_,X).
:- plan(X), not realised(X).
:- w(_,_,_,_,_,X), not plan(X).
:- unmapped(_,_).
