// LD_PRELOAD guard for measure.mjs: the probe may reach only the local proxy that logs where it wanted to go.
// Every other connection, the system resolver's sockets and every datagram fail with ENETUNREACH and are written to
// NET_GUARD_LOG, so nothing leaves the computer even when the library ignores the proxy settings.
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

static void note(const char* call, const struct sockaddr* addr) {
  const char* path = getenv("NET_GUARD_LOG");
  if (!path) return;
  char host[128] = "?";
  int port = 0;
  if (addr->sa_family == AF_INET) {
    const struct sockaddr_in* in = (const struct sockaddr_in*)addr;
    inet_ntop(AF_INET, &in->sin_addr, host, sizeof host);
    port = ntohs(in->sin_port);
  } else if (addr->sa_family == AF_INET6) {
    const struct sockaddr_in6* in6 = (const struct sockaddr_in6*)addr;
    inet_ntop(AF_INET6, &in6->sin6_addr, host, sizeof host);
    port = ntohs(in6->sin6_port);
  } else if (addr->sa_family == AF_UNIX) {
    snprintf(host, sizeof host, "%s", ((const struct sockaddr_un*)addr)->sun_path);
  }
  char line[320];
  int length = snprintf(line, sizeof line, "blocked %s pid=%d family=%d %s %d\n", call, getpid(), addr->sa_family,
                        host, port);
  int fd = open(path, O_WRONLY | O_APPEND | O_CREAT, 0600);
  if (fd < 0) return;
  if (write(fd, line, length) < 0) {
  }
  close(fd);
}

static int allowed(const struct sockaddr* addr) {
  if (!addr || addr->sa_family == AF_NETLINK) return 1;
  if (addr->sa_family == AF_UNIX) {
    const char* path = ((const struct sockaddr_un*)addr)->sun_path;
    return strstr(path, "resolve") == NULL && strstr(path, "nscd") == NULL;
  }
  if (addr->sa_family == AF_INET) {
    const struct sockaddr_in* in = (const struct sockaddr_in*)addr;
    const char* port = getenv("NET_GUARD_PROXY_PORT");
    return in->sin_addr.s_addr == htonl(INADDR_LOOPBACK) && port && ntohs(in->sin_port) == atoi(port);
  }
  return 0;
}

int connect(int fd, const struct sockaddr* addr, socklen_t length) {
  static int (*real)(int, const struct sockaddr*, socklen_t);
  if (!allowed(addr)) {
    note("connect", addr);
    errno = ENETUNREACH;
    return -1;
  }
  if (!real) real = dlsym(RTLD_NEXT, "connect");
  return real(fd, addr, length);
}

ssize_t sendto(int fd, const void* data, size_t size, int flags, const struct sockaddr* addr, socklen_t length) {
  static ssize_t (*real)(int, const void*, size_t, int, const struct sockaddr*, socklen_t);
  if (addr && !allowed(addr)) {
    note("sendto", addr);
    errno = ENETUNREACH;
    return -1;
  }
  if (!real) real = dlsym(RTLD_NEXT, "sendto");
  return real(fd, data, size, flags, addr, length);
}

ssize_t sendmsg(int fd, const struct msghdr* message, int flags) {
  static ssize_t (*real)(int, const struct msghdr*, int);
  if (message && message->msg_name && !allowed(message->msg_name)) {
    note("sendmsg", message->msg_name);
    errno = ENETUNREACH;
    return -1;
  }
  if (!real) real = dlsym(RTLD_NEXT, "sendmsg");
  return real(fd, message, flags);
}
