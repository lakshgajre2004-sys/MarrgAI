try {
    require('puppeteer');
    console.log('puppeteer installed');
} catch (e) {
    console.log('puppeteer NOT installed');
}

try {
    require('playwright');
    console.log('playwright installed');
} catch (e) {
    console.log('playwright NOT installed');
}
