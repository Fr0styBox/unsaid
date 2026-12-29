// Runs Unsaid (the real unsaid.py) in Pyodide, off the page's thread. Used by try-engine.js only.
// Logs live in Pyodide's memory for one call and are then deleted. Nothing is sent or stored.
const CDN = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
let py, web;

const say = progress => postMessage({ progress });

async function start() {
  if (web) return;
  say('Loading Python');
  const { loadPyodide } = await import(CDN + 'pyodide.mjs');
  py = await loadPyodide({ indexURL: CDN });
  say('Loading Unsaid');
  py.FS.mkdirTree('/app/engine');
  await Promise.all(['unsaid.py', 'web.py', 'engine/engine.py'].map(async name => {
    const res = await fetch(new URL('py/' + name, import.meta.url));
    if (!res.ok) throw new Error(`Cannot load py/${name}: ${res.status}`);
    py.FS.writeFile('/app/' + name, await res.text());
  }));
  py.runPython("import sys; sys.path.insert(0, '/app')");
  web = py.pyimport('web');
  say('Ready');
}

async function run(op, args) {
  await start();
  if (op === 'start') return null;
  const written = [];
  // the path is what error messages call the file: "old log", "undo log 2"
  const put = async (data, path) => {
    if (typeof data !== 'string' && !(data instanceof Blob)) throw new Error(`${path}: give it as text or as a File`);
    py.FS.writeFile(path, typeof data === 'string' ? data : new Uint8Array(await data.arrayBuffer()));
    written.push(path);
    return path;
  };
  const many = (list = [], role) => Promise.all(list.map((d, i) => put(d, `${role} log ${i + 1}`)));
  try {
    let paths;
    if (op === 'tools') paths = { log: await put(args, 'log') };
    else {
      const { old, new: after, undo = [], again, also, actions = [], key } = args;
      paths = {
        old: await put(old, 'old log'),
        new: await put(after, 'new log'),
        undo: await Promise.all(undo.map(async (u, i) => ({ name: u.name, path: await put(u.text, `undo log ${i + 1}`) }))),
        again: await many(again, 'again'),
        also: await many(also, 'also'),
        actions,
        key: key ? await put(typeof key === 'string' || key instanceof Blob ? key : JSON.stringify(key), 'key') : null,
      };
    }
    const { result, error } = JSON.parse(web.call(op, JSON.stringify(paths)));
    if (error) throw new Error(error);
    return result;
  } finally {
    for (const path of written) py.FS.unlink(path);
  }
}

let queue = Promise.resolve(); // one call at a time: they share file names
onmessage = ({ data: { id, op, args } }) => {
  queue = queue.then(() => run(op, args)).then(
    result => postMessage({ id, result }),
    e => postMessage({ id, error: e.message }));
};
