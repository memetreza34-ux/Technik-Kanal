import { Composition, registerRoot } from "remotion";
import { Phase05BulbCompare } from "../../src/short/Phase05BulbCompare";

export const Phase05Root = () => {
  return (
    <Composition
      id="Phase05BulbCompare"
      component={Phase05BulbCompare}
      durationInFrames={270}
      fps={30}
      width={540}
      height={960}
    />
  );
};

registerRoot(Phase05Root);
