# Minimal caller for the end-to-end workflow test. Never deployed.
.PHONY: web-dist
web-dist:
	mkdir -p out/dist/web
	printf 'int main(void) { return 0; }\n' > out/example.c
	printf '%s\n' 'cmake_minimum_required(VERSION 3.16)' 'project(smoke C)' 'add_executable(index example.c)' > out/CMakeLists.txt
	emcmake cmake -S out -B out/build -DCMAKE_RUNTIME_OUTPUT_DIRECTORY="$(CURDIR)/out/dist/web"
	cmake --build out/build -j 4
	test -s out/dist/web/index.wasm
	printf '<title>Portarium test</title><script src="index.js"></script>' > out/dist/web/index.html
	cp assets/portarium.png assets/social-preview.png
