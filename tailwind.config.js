const path = require('path');

/**
 * Tailwind is precompiled so the site ships CSS instead of the Play CDN.
 * Rebuild after editing panorama pages' classes:
 *
 *   npx tailwindcss@3.4.17 -i assets/tailwind.input.css -o assets/tailwind.css --minify
 */
module.exports = {
  content: ['chapmanhill', 'signaux', 'oryprejaggedhump', 'lepouce', 'oryhighwayhump']
    .map((dir) => path.join(__dirname, dir, 'index.html')),
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        darkbg: '#111111',
        darkcard: '#161616',
        darkborder: '#262626',
        gold: {
          DEFAULT: '#a17f48',
          light: '#bfa168',
          dark: '#7e6133',
          glow: 'rgba(161, 127, 72, 0.15)'
        }
      },
      fontFamily: {
        serif: ['"Noto Serif"', 'serif']
      }
    }
  },
  plugins: []
};
