import axios from 'axios';

// Do not import the pilot's session, refresh interceptors, or persisted tokens.
export default axios.create({ baseURL: '/_mail-trial/api', timeout: 15000 });
