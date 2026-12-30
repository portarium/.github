# Minimal caller for the end-to-end workflow test. Never deployed.
.PHONY: web-dist
web-dist:
	mkdir -p out/dist/web
	printf 'int main(void) { return 0; }\n' > out/example.c
	emcc out/example.c -o out/dist/web/index.js
	printf '<title>Portarium test</title><script src="index.js"></script>' > out/dist/web/index.html
	cp assets/portarium.png assets/social-preview.png
