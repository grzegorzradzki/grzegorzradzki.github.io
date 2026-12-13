
const currentUrl = window.location.href;
const siteUrl = "https://grzegorzradzki.github.io";
let updatedUrl = currentUrl.replace("https://grzegorzradzki.github.io", "");
if (currentUrl.length == updatedUrl.length && currentUrl.startsWith("http://127.0.0.1")) {
  const otherSiteUrl = siteUrl.replace("localhost", "127.0.0.1");
  updatedUrl = currentUrl.replace(otherSiteUrl + "", "");
}
if ("".length > 0) {
  updatedUrl = updatedUrl.replace("/", "");
}
// get the ninja-keys element
const ninja = document.querySelector('ninja-keys');

// add the home and posts menu items
ninja.data = [{
    id: "nav-o-mnie",
    title: "o mnie",
    section: "Menu nawigacji",
    handler: () => {
      window.location.href = "/";
    },
  },{id: "nav-publikacje",
          title: "publikacje",
          description: "publikacje w odwrotnej kolejności chronologicznej, aktualizowane automatycznie z profili ORCID, Crossref i OpenAlex.",
          section: "Menu nawigacji",
          handler: () => {
            window.location.href = "/publications/";
          },
        },{id: "nav-konferencje",
          title: "konferencje",
          description: "wystąpienia konferencyjne w odwrotnej kolejności chronologicznej.",
          section: "Menu nawigacji",
          handler: () => {
            window.location.href = "/talks/";
          },
        },{id: "nav-działalność",
          title: "działalność",
          description: "role w komitetach konferencyjnych oraz działalność recenzencka (synchronizowana z ORCID).",
          section: "Menu nawigacji",
          handler: () => {
            window.location.href = "/service/";
          },
        },{
        id: 'social-orcid',
        title: 'ORCID',
        section: 'Profile',
        handler: () => {
          window.open("https://orcid.org/0000-0002-0688-1764", "_blank");
        },
      },{
        id: 'social-scholar',
        title: 'Google Scholar',
        section: 'Profile',
        handler: () => {
          window.open("https://scholar.google.com/citations?user=jseEtbAAAAAJ", "_blank");
        },
      },{
        id: 'social-researchgate',
        title: 'ResearchGate',
        section: 'Profile',
        handler: () => {
          window.open("https://www.researchgate.net/profile/Grzegorz-Radzki/", "_blank");
        },
      },{
        id: 'social-linkedin',
        title: 'LinkedIn',
        section: 'Profile',
        handler: () => {
          window.open("https://www.linkedin.com/in/grzegorz-radzki-ph-d-3567a8167", "_blank");
        },
      },{
        id: 'social-scopus',
        title: 'Scopus',
        section: 'Profile',
        handler: () => {
          window.open("https://www.scopus.com/authid/detail.uri?authorId=57214119273", "_blank");
        },
      },{
        id: 'social-email',
        title: 'Wyślij e-mail',
        section: 'Profile',
        handler: () => {
          window.open("mailto:%67%72%7A%65%67%6F%72%7A.%72%61%64%7A%6B%69[%61%74]%74%75.%6B%6F%73%7A%61%6C%69%6E.%70%6C", "_blank");
        },
      },{
          id: 'lang-en',
          title: 'en',
          section: 'Języki',
          handler: () => {
            window.location.href = "/en" + updatedUrl;
          },
        },{
      id: 'light-theme',
      title: 'Motyw jasny',
      description: 'Przełącz stronę na motyw jasny',
      section: 'Motyw',
      handler: () => {
        setThemeSetting("light");
      },
    },
    {
      id: 'dark-theme',
      title: 'Motyw ciemny',
      description: 'Przełącz stronę na motyw ciemny',
      section: 'Motyw',
      handler: () => {
        setThemeSetting("dark");
      },
    },
    {
      id: 'system-theme',
      title: 'Motyw systemowy',
      description: 'Użyj motywu systemowego',
      section: 'Motyw',
      handler: () => {
        setThemeSetting("system");
      },
    },];
