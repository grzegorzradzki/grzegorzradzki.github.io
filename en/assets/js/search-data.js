
const currentUrl = window.location.href;
const siteUrl = "https://grzegorzradzki.github.io";
let updatedUrl = currentUrl.replace("https://grzegorzradzki.github.io", "");
if (currentUrl.length == updatedUrl.length && currentUrl.startsWith("http://127.0.0.1")) {
  const otherSiteUrl = siteUrl.replace("localhost", "127.0.0.1");
  updatedUrl = currentUrl.replace(otherSiteUrl + "", "");
}
if ("en".length > 0) {
  updatedUrl = updatedUrl.replace("/en", "");
}
// get the ninja-keys element
const ninja = document.querySelector('ninja-keys');

// add the home and posts menu items
ninja.data = [{
    id: "nav-about",
    title: "about",
    section: "Navigation menu",
    handler: () => {
      window.location.href = "/en/";
    },
  },{id: "nav-publications",
          title: "publications",
          description: "publications in reverse chronological order, updated automatically from ORCID, Crossref, and OpenAlex.",
          section: "Navigation menu",
          handler: () => {
            window.location.href = "/en/publications/";
          },
        },{id: "nav-talks",
          title: "talks",
          description: "conference presentations in reverse chronological order.",
          section: "Navigation menu",
          handler: () => {
            window.location.href = "/en/talks/";
          },
        },{id: "nav-service",
          title: "service",
          description: "conference committee roles and peer review activity (synced with ORCID).",
          section: "Navigation menu",
          handler: () => {
            window.location.href = "/en/service/";
          },
        },{
        id: 'social-orcid',
        title: 'ORCID',
        section: 'Socials',
        handler: () => {
          window.open("https://orcid.org/0000-0002-0688-1764", "_blank");
        },
      },{
        id: 'social-scholar',
        title: 'Google Scholar',
        section: 'Socials',
        handler: () => {
          window.open("https://scholar.google.com/citations?user=jseEtbAAAAAJ", "_blank");
        },
      },{
        id: 'social-researchgate',
        title: 'ResearchGate',
        section: 'Socials',
        handler: () => {
          window.open("https://www.researchgate.net/profile/Grzegorz-Radzki/", "_blank");
        },
      },{
        id: 'social-linkedin',
        title: 'LinkedIn',
        section: 'Socials',
        handler: () => {
          window.open("https://www.linkedin.com/in/grzegorz-radzki-ph-d-3567a8167", "_blank");
        },
      },{
        id: 'social-scopus',
        title: 'Scopus',
        section: 'Socials',
        handler: () => {
          window.open("https://www.scopus.com/authid/detail.uri?authorId=57214119273", "_blank");
        },
      },{
        id: 'social-email',
        title: 'Send an email',
        section: 'Socials',
        handler: () => {
          window.open("mailto:%67%72%7A%65%67%6F%72%7A.%72%61%64%7A%6B%69[%61%74]%74%75.%6B%6F%73%7A%61%6C%69%6E.%70%6C", "_blank");
        },
      },{
          id: 'lang-pl',
          title: 'pl',
          section: 'Languages',
          handler: () => {
            window.location.href = "" + updatedUrl;
          },
        },{
      id: 'light-theme',
      title: 'Change theme to light',
      description: 'Change the theme of the site to Light',
      section: 'Theme',
      handler: () => {
        setThemeSetting("light");
      },
    },
    {
      id: 'dark-theme',
      title: 'Change theme to dark',
      description: 'Change the theme of the site to Dark',
      section: 'Theme',
      handler: () => {
        setThemeSetting("dark");
      },
    },
    {
      id: 'system-theme',
      title: 'Use system default theme',
      description: 'Change the theme of the site to System Default',
      section: 'Theme',
      handler: () => {
        setThemeSetting("system");
      },
    },];
