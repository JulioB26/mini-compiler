    x := 3
    y := 8
    t1 := x < y
    lt := t1
    t2 := x == y
    same := t2
    ifFalse lt goto L1
    if same goto L1
    t3 := true
    goto L2
L1:
    t3 := false
L2:
    both := t3
    print lt
    print same
    t4 := x >= 3
    print t4
    t5 := x != y
    print t5
    print both
    if same goto L5
    ifFalse x > y goto L3
L5:
    t6 := true
    goto L4
L3:
    t6 := false
L4:
    print t6
    t7 := lt == both
    print t7
    t8 := x <= y
    t9 := ! t8
    print t9
