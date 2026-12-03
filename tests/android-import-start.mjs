import {connect} from '../tools/release/android-cdp.mjs';
const c=await connect();try{if(await c.evaluate("document.getElementById('settings').hidden"))await c.tap('#settings-toggle');await c.evaluate("Module.FS.unlink('/data/2.rpg');true");await c.tap('label.import');}finally{c.close();}

