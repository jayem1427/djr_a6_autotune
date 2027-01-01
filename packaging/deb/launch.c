/* SPDX-License-Identifier: GPL-3.0-or-later
 *
 * djr_a6_autotune-launch: starts DJR A6 Autotune with the four capabilities the
 * real-time core needs, without a capability on the Python interpreter and
 * without a log out / log in.
 *
 * The package gives this file (and only this file) the permitted capabilities
 *   cap_net_raw, cap_net_admin   open the EtherCAT port, promiscuous mode
 *   cap_sys_nice                 SCHED_FIFO for the cyclic thread
 *   cap_ipc_lock                 mlockall
 * It hands them to one fixed program and nothing else:
 *
 *   /usr/bin/python3 -I /usr/lib/djr_a6_autotune/launch.py <arguments>
 *
 * What keeps the capabilities out of other code:
 *   - Only members of the group below get them (read from the group database
 *     now, so adding a user takes effect at once). Anyone else gets the app
 *     with no capabilities: the simulator still works.
 *   - The interpreter and the script are fixed absolute paths, owned by root.
 *     Arguments come after the script, so none can be read as a Python option.
 *   - The environment is rebuilt from a short allow-list. PYTHON*, LD_*,
 *     GTK_*, QT_* and the app's own DJR_A6_AUTOTUNE_* overrides never get
 *     through. -I makes Python ignore the working folder and the user's
 *     site-packages.
 *   - launch.py clears the ambient set before anything else runs, so nothing
 *     the app starts (a browser, sudo) inherits a capability.
 *
 * It does not defend against a program that already runs as a member of the
 * group: that program can use the app itself. See docs/PERMISSIONS.md.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <grp.h>
#include <linux/capability.h>
#include <pwd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <unistd.h>

#ifndef DJR_PYTHON
#define DJR_PYTHON "/usr/bin/python3"
#endif
#ifndef DJR_SCRIPT
#define DJR_SCRIPT "/usr/lib/djr_a6_autotune/launch.py"
#endif
#ifndef DJR_GROUP
#define DJR_GROUP "djr-a6-autotune"
#endif

static const int WANTED[] = { CAP_NET_RAW, CAP_NET_ADMIN, CAP_SYS_NICE, CAP_IPC_LOCK };
#define N_WANTED ((int)(sizeof WANTED / sizeof WANTED[0]))

/* Passed through when set and sane. Everything else is dropped. */
static const char *const PASS[] = {
    "LANG", "LC_ALL", "LC_MESSAGES", "LC_NUMERIC", "LC_TIME", "LC_CTYPE", "TZ", "TERM", "COLORTERM",
    "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "XDG_RUNTIME_DIR", "XDG_SESSION_TYPE",
    "XDG_CURRENT_DESKTOP", "DBUS_SESSION_BUS_ADDRESS", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
    "BROWSER", NULL
};

static int member(uid_t uid, const struct passwd *pw)
{
    struct group *gr;
    gid_t *list;
    int n = 64, i, found = 0;
    if (uid == 0) return 1;
    if (!pw) return 0;
    gr = getgrnam(DJR_GROUP);
    if (!gr) return 0;
    list = malloc((size_t)n * sizeof *list);
    if (!list) return 0;
    if (getgrouplist(pw->pw_name, pw->pw_gid, list, &n) < 0) {
        gid_t *bigger = realloc(list, (size_t)n * sizeof *list);
        if (!bigger) { free(list); return 0; }
        list = bigger;
        if (getgrouplist(pw->pw_name, pw->pw_gid, list, &n) < 0) { free(list); return 0; }
    }
    for (i = 0; i < n; i++)
        if (list[i] == gr->gr_gid) found = 1;
    free(list);
    return found;
}

/* A value is passed on only if it is short and printable. */
static int sane(const char *v)
{
    size_t n = strlen(v), i;
    if (n == 0 || n > 512) return 0;
    for (i = 0; i < n; i++)
        if ((unsigned char)v[i] < 0x20 || (unsigned char)v[i] == 0x7f) return 0;
    return 1;
}

static int root_owned(const char *path)
{
    struct stat st;
    if (stat(path, &st) != 0) return 0;
    return st.st_uid == 0 && !(st.st_mode & (S_IWGRP | S_IWOTH));
}

/* Returns 1 when all four capabilities are in the ambient set. */
static int raise_ambient(void)
{
    struct __user_cap_header_struct hdr = { _LINUX_CAPABILITY_VERSION_3, 0 };
    struct __user_cap_data_struct data[2];
    int i;
    memset(data, 0, sizeof data);
    if (syscall(SYS_capget, &hdr, data) != 0) return 0;
    for (i = 0; i < N_WANTED; i++) {
        unsigned bit = 1u << (WANTED[i] & 31);
        int w = WANTED[i] >> 5;
        if (!(data[w].permitted & bit)) return 0; /* setcap not done, or a nosuid mount */
        data[w].inheritable |= bit;
    }
    if (syscall(SYS_capset, &hdr, data) != 0) return 0;
    for (i = 0; i < N_WANTED; i++)
        if (prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_RAISE, WANTED[i], 0, 0) != 0) return 0;
    return 1;
}

static void drop_all(void)
{
    struct __user_cap_header_struct hdr = { _LINUX_CAPABILITY_VERSION_3, 0 };
    struct __user_cap_data_struct data[2];
    memset(data, 0, sizeof data);
    prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL, 0, 0, 0);
    if (getuid() != 0) syscall(SYS_capset, &hdr, data);
}

int main(int argc, char **argv)
{
    uid_t uid = getuid();
    struct passwd *pw = getpwuid(uid);
    char *env[48];
    static char store[48][600];
    char **args;
    int n = 0, i, caps;
    const char *state;

    if (!root_owned(DJR_PYTHON) || !root_owned(DJR_SCRIPT)) {
        fprintf(stderr, "djr_a6_autotune: %s or %s is missing or not owned by root\n", DJR_PYTHON, DJR_SCRIPT);
        return 126;
    }

    if (!member(uid, pw)) {
        drop_all();
        caps = 0;
        state = "not-member";
    } else if (raise_ambient()) {
        caps = 1;
        state = "ok";
    } else {
        drop_all();
        caps = 0;
        state = "no-file-caps";
    }

#define PUT(...) do { snprintf(store[n], sizeof store[n], __VA_ARGS__); env[n] = store[n]; n++; } while (0)
    PUT("PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin");
    if (pw && pw->pw_dir && sane(pw->pw_dir)) PUT("HOME=%s", pw->pw_dir);
    if (pw && pw->pw_name && sane(pw->pw_name)) {
        PUT("USER=%s", pw->pw_name);
        PUT("LOGNAME=%s", pw->pw_name);
    }
    for (i = 0; PASS[i]; i++) {
        const char *v = getenv(PASS[i]);
        if (v && sane(v)) PUT("%s=%s", PASS[i], v);
    }
    PUT("DJR_A6_AUTOTUNE_LAUNCHER=%s", state);
    PUT("DJR_A6_AUTOTUNE_GROUP=%s", DJR_GROUP);
    env[n] = NULL;
    (void)caps;

    args = calloc((size_t)argc + 4, sizeof *args);
    if (!args) return 126;
    /* argv[0] is the interpreter's own path: Python finds sys.executable and
     * its prefix from it. "djr_a6_autotune" made Python search PATH and take
     * this launcher as sys.executable, so "sys.executable -m venv" (mcp
     * --install-sdk) started the app again instead of Python. */
    args[0] = DJR_PYTHON;
    args[1] = "-I";
    args[2] = DJR_SCRIPT;
    for (i = 1; i < argc; i++) args[i + 2] = argv[i];
    args[argc + 2] = NULL;

    execve(DJR_PYTHON, args, env);
    fprintf(stderr, "djr_a6_autotune: cannot start %s: %s\n", DJR_PYTHON, strerror(errno));
    return 127;
}
