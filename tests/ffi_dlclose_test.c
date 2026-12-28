#define _DEFAULT_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

static int child(const char *lib) {
    void *h = dlopen(lib, RTLD_NOW);
    if (!h) {
        fprintf(stderr, "dlopen failed: %s\n", dlerror());
        return 2;
    }
    uint64_t (*mk)(void) = (uint64_t (*)(void))dlsym(h, "bm_new");
    int (*load)(uint64_t, const char *) = (int (*)(uint64_t, const char *))dlsym(h, "bm_load_file");
    int (*resize)(uint64_t, uint64_t, uint64_t) = (int (*)(uint64_t, uint64_t, uint64_t))dlsym(h, "bm_resize");
    void (*free_w)(uint64_t) = (void (*)(uint64_t))dlsym(h, "bm_free");
    if (!mk || !load || !resize || !free_w) return 2;
    uint64_t w = mk();
    int bad = load(w, "gradient:red-blue") | resize(w, 1500, 1200);
    for (int i = 0; i < 4; i++) bad |= resize(w, 700 + (uint64_t)i, 500);
    free_w(w);
    dlclose(h);
    usleep(50000);
    return bad ? 3 : 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: %s PATH_TO_LIBBLOODMAGICK_SO\n", argv[0]);
        return 2;
    }
    int crashed = 0, failed = 0;
    for (int i = 0; i < 200; i++) {
        pid_t p = fork();
        int s = 0;
        if (p < 0) return 2;
        if (!p) _exit(child(argv[1]));
        waitpid(p, &s, 0);
        crashed += WIFSIGNALED(s);
        failed += WIFEXITED(s) && WEXITSTATUS(s);
    }
    printf("crashed %d, failed %d, of 200\n", crashed, failed);
    return crashed || failed;
}
