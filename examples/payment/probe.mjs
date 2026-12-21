import { allow } from './payment.mjs';

for (let i = 2; i < process.argv.length; i += 5) {
    console.log(allow(...process.argv.slice(i, i + 5).map(BigInt)));
}
