PLUGIN = RanobeDB.zip
FILES = __init__.py api.py config.py plugin-import-name-ranobedb.txt

$(PLUGIN): $(FILES)
	zip -j $(PLUGIN) $(FILES)

install: $(PLUGIN)
	calibre-customize -a $(PLUGIN)

clean:
	rm -f $(PLUGIN)
