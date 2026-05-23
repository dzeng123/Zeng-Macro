Remove-Item -Recurse -Force public -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force resources -ErrorAction SilentlyContinue
hugo server --disableFastRender --ignoreCache