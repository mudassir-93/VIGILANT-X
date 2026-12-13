CC ?= cc
QCC ?= qcc
QNX_TARGET_TRIPLET ?= gcc_ntox86_64
CPPFLAGS := -Iinclude
CFLAGS := -std=c11 -O2 -Wall -Wextra -Werror -pedantic
LDLIBS := -lm
CORE := src/safety_engine.c

.PHONY: host-test host-self-test qnx-build clean

host-test:
	@mkdir -p build/host
	$(CC) $(CPPFLAGS) $(CFLAGS) $(CORE) tests/test_safety_engine.c $(LDLIBS) -o build/host/test_safety_engine
	./build/host/test_safety_engine

host-self-test:
	@mkdir -p build/host
	$(CC) $(CPPFLAGS) $(CFLAGS) $(CORE) src/qnx_safety_engine_main.c $(LDLIBS) -o build/host/vigilantx_safety_engine
	./build/host/vigilantx_safety_engine --self-test

qnx-build:
	./tools/build-qnx.sh

clean:
	rm -rf build
