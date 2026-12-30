# Crimpdeq Web

[Website content license](LICENSE) · [Hardware and software licenses](https://github.com/crimpdeq/.github#licenses)

Crimpdeq website

## Checks

Pull requests and deploys run these checks (the HTML validator needs Node, and downloads Java if it is missing):

```sh
python3 scripts/check_links.py
npx --yes vnu-jar@26.12.22 --skip-non-html web
```

The link check covers files in `web/`, anchors and `https://crimpdeq.com` URLs. It doesn't check external links.
