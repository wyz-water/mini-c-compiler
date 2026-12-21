int n;
int sum = 0;
read(n);
if (n < 0) {
    write(0);
} else {
    while (n > 0) {
        sum = sum + n;
        n = n - 1;
    }
    write(sum);
}
