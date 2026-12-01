    x := 0
    ifFalse x != 0 goto L1
    t1 := 10 / x
    ifFalse t1 > 1 goto L1
    print 1
    goto L2
L1:
    print 0
L2:
    if x == 0 goto L4
    t2 := 10 / x
    ifFalse t2 > 1 goto L3
L4:
    print 2
L3:
    if x == 0 goto L7
    t4 := 100 / x
    ifFalse t4 == 5 goto L5
L7:
    t3 := true
    goto L6
L5:
    t3 := false
L6:
    safe := t3
    print safe
    k := 0
L8:
    if k >= 3 goto L9
    if k == 10 goto L9
    t5 := k + 1
    k := t5
    goto L8
L9:
    print k
