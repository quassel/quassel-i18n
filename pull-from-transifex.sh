#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

tx pull --all "$@"

for po in *.po; do
    basename "${po%.po}"
done | LC_ALL=C sort > LINGUAS

./update-translators.py

git add -- *.po LINGUAS translators.json

if git diff --cached --quiet; then
    echo "No translation changes from Transifex."
    exit 0
fi

translators=""
while read -r _mode pofile; do
    translator=$(git diff --cached -- "$pofile" | perl -le '
        my $done = 0;
        while (<>) {
            next if $done;
            if (/^(?:\+(?:#|.*?:)|[ +]"Last-Translator:) *(.*?)(<[^@>]+@[^>]+>)/p) {
                $xltrs{$2} = $1 unless $xltrs{$2};
                $done = 1 if $& =~ /Last-Translator:/;
            }
        }
        push(@out, $n.$e) while (($e, $n) = each %xltrs);
        print(join(", ", @out));
    ')
    lang="${pofile%.po}"
    if [ -n "$translator" ]; then
        translators="${translators} - ${lang}: ${translator}"$'\n'
    fi
done < <(git status --porcelain -- '*.po' | grep -E '^[AM]  ')

stats=$(for i in *.po; do
    msgfmt --statistics -o /dev/null "$i" 2>&1
done | perl -ne '/([0-9]+) translated/ and $translated+=$1;
                 END { printf("%d translated messages", $translated); }')

commit_msg="Update translations from Transifex

${stats}"
if [ -n "$translators" ]; then
    commit_msg="${commit_msg}

Many thanks to:
${translators%$'\n'}"
fi

git commit -m "$commit_msg"
