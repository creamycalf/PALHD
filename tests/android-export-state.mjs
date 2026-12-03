import {connect} from '../tools/release/android-cdp.mjs';
const c=await connect();try{console.log(await c.evaluate(`({status:document.getElementById('save-status').textContent,settingsHidden:document.getElementById('settings').hidden,androidType:typeof PALAndroid,saveType:typeof PALAndroid.save})`));await c.screenshot('qa/android-r3-export-view.png');}finally{c.close();}
