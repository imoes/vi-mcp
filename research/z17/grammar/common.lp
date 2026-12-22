% Z17 provenance (PREREG_Z17 §4.2, H3): every token realises a plan atom, and every plan atom is realised.
realised(X) :- w(_,_,_,_,_,X).
:- plan(X), not realised(X).
:- w(_,_,_,_,_,X), not plan(X).
