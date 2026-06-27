import { createTheme, type MantineColorsTuple } from '@mantine/core';

const himayaGreen: MantineColorsTuple = [
  '#e8f7f1',
  '#d1eee3',
  '#a6ddca',
  '#78cbae',
  '#52bb97',
  '#39b188',
  '#2aa77e',
  '#1b936d',
  '#0e825f',
  '#006f50',
];

export const theme = createTheme({
  primaryColor: 'himayaGreen',
  colors: { himayaGreen },
  fontFamily: 'IBM Plex Sans Arabic, Tahoma, Arial, sans-serif',
  defaultRadius: 'md',
});
