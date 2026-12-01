    a := 1071
    b := 462
L1:
    ifFalse b != 0 goto L2
    t1 := a / b
    t2 := t1 * b
    t3 := a - t2
    r := t3
    a := b
    b := r
    goto L1
L2:
    print a
    f0 := 0
    f1 := 1
    i := 0
L3:
    ifFalse i < 10 goto L4
    print f0
    t4 := f0 + f1
    next := t4
    f0 := f1
    f1 := next
    t5 := i + 1
    i := t5
    goto L3
L4:
