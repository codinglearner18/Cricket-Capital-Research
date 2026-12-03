# Publish Cricket Capital Research on GitHub Pages

## Upload the ready-to-host website

1. Download and extract `CCR-GitHub-Pages.zip`. It contains one file named `index.html`.
2. On GitHub, create a **Public** repository named `cricket-capital-research`. Add a README during setup to initialise the `main` branch.
3. From the repository’s **Code** tab, choose **Add file → Upload files**. Upload the extracted `index.html` to the top level and commit it to `main`. [GitHub’s browser upload guide](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)
4. Go to **Settings → Pages**. Under **Build and deployment**, choose **Deploy from a branch**, select **main** and **/ (root)**, then click **Save**. [GitHub Pages configuration guide](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
5. Wait for GitHub to finish building, then use **Visit site** in **Settings → Pages**. Open the URL in a private browser window to check that public visitors can open it. Test the squad selector, a linked player profile, and the import logbook.

The website file includes the styles, scripts, 809 player profiles, team snapshots, and calculations. The published page uses the packaged snapshot. To update it, commit a fresh `index.html` to the same branch.

## Maintain the source project

`Cricket-Capital-Research.zip` contains the editable source, Python data builder, tests, and GitHub Actions workflows. Keep it for future development. To publish from the full source repository, use the **GitHub Actions** publishing method in its README instead of the branch settings in step 4. The source ZIP also includes the methodology, data dictionary and test report.
