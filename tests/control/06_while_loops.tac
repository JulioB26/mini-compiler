    i := 1
    sum := 0
L1:
    ifFalse i <= 10 goto L2
    t1 := sum + i
    sum := t1
    t2 := i + 1
    i := t2
    goto L1
L2:
    print sum
    n := 5
    fact := 1
L3:
    ifFalse n > 1 goto L4
    t3 := fact * n
    fact := t3
    t4 := n - 1
    n := t4
    goto L3
L4:
    print fact
L5:
    goto L6
    print 999
    goto L5
L6:
    print i
