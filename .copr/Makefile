# Copr builds the source package with: make -f .copr/Makefile srpm outdir=DIR
name := plasma-material3
spec := packaging/$(name).spec
version = $(shell sed -n 's/^Version: *//p' $(spec))

srpm:
	{ command -v git && command -v rpmbuild; } >/dev/null || dnf -y install git-core rpm-build
	git -c safe.directory="$(CURDIR)" archive --prefix=$(name)-$(version)/ -o "$(outdir)/$(name)-$(version).tar.gz" HEAD
	rpmbuild -bs --define "_sourcedir $(outdir)" --define "_srcrpmdir $(outdir)" $(spec)
.PHONY: srpm
